#!/usr/bin/env python3
"""Boot the pack as a headless NeoForge dedicated server and report the result.

Usage: python3 scripts/boot_test.py [pack-name] [--dir WORKDIR] [--timeout SECONDS] [--boots N]
                                   [--locate-timeout SECONDS] [--no-locate]

Reads the committed packs/<name>/packwiz/ files (so it tests exactly what
Prism ships), installs the pinned NeoForge server, downloads every mod whose
side is "server" or "both" (hash-checked), accepts the EULA, starts the server
with a small pre-generated world and waits for "Done (". It then sends "stop".

Exit code 0 = server reached "Done"; 1 = crash, timeout or download error.
With --boots N the server is started N times (fresh world each time) to catch
intermittent crashes. If packs/<name>/locate.json exists (dimension -> list of
structure ids, optional "_max_distance", "_seed" and "_namespaces"), every listed structure is located with /locate on the first
boot before "stop"; an unknown id or a structure that can't be found fails the
test (boss arenas that never generate are invisible to a plain boot). Every boot
also sends "give @a <id>" for each questbook item id and fails on "Unknown item",
and "execute if entity @e[type=<id>,limit=1]" for each kill-task entity id (fails on an unknown type),
which catches ids the jar scan can't (a model or lang key with no registered item). The last log lines, any crash report, and mod-loading errors are printed.
A call into a parent mod (Create, Mekanism, AE2, Ars Nouveau, Iron's Spells...) that no longer resolves fails the test before the boot (see link_check.py).
A recipe, loot table, tag or advancement that fails to load also fails the test, unless packs/<name>/known_errors.json
lists it (see log_errors.py). If packs/<name>/live.json exists, its in-game checks (see LiveChecks) run before the locates.
Needs Java 21 on PATH.
"""
import argparse, atexit, fcntl, hashlib, json, os, pathlib, re, shutil, signal, subprocess, sys, threading, time, tomllib, urllib.parse, urllib.request, zipfile

import ids, link_check, log_errors

UA = {"User-Agent": "PapiiBones/modpacks boot_test"}
ROOT = pathlib.Path(__file__).resolve().parent.parent


def fetch(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** (attempt + 1))


def mod_url(entry):
    dl = entry["download"]
    if dl.get("url"):
        return dl["url"]
    fid = entry["update"]["curseforge"]["file-id"]
    return f"https://edge.forgecdn.net/files/{fid // 1000}/{fid % 1000}/{urllib.parse.quote(entry['filename'])}"


def missing_quest_ids(pack_dir, mods):
    """Modded item, entity and advancement ids used in quests/*.json that no server-side jar defines (tables/ included).

    Items: an item model, an item. lang key, or a block. key with a blockstate of the same id. Entities: an entity. lang key.
    Advancements: a data/<ns>/advancement(s)/<path>.json file, in a jar or in the pack's own datapacks. minecraft: ids are skipped.
    Returns a list of "kind id" strings.
    """
    used = {"item": set(), "entity": set(), "advancement": set()}
    for f in (pack_dir / "quests").rglob("*.json"):
        t = f.read_text()
        used["item"] |= set(re.findall(r'"(?:item|icon)": "([a-z0-9_.-]+:[a-z0-9_/.-]+)"', t))
        used["entity"] |= set(re.findall(r'"kill"\s*:\s*"([a-z0-9_.-]+:[a-z0-9_/.-]+)"', t))
        used["advancement"] |= set(re.findall(r'"advancement": "([a-z0-9_.-]+:[a-z0-9_/.-]+)"', t))
    used = {k: {i for i in v if not i.startswith("minecraft:")} for k, v in used.items()}
    if not any(used.values()):
        return []
    known = ids.scan(mods)  # same scanner as scripts/ids.py, jar-in-jar included
    for f in (pack_dir / "overrides").glob("config/paxi/datapacks/*/data/*/advancement/**/*.json"):  # our own
        ns, path = f.relative_to(pack_dir / "overrides").as_posix().split("/data/", 1)[1].split("/advancement/", 1)
        known["advancement"].add(f"{ns}:{path.removesuffix('.json')}")
    return sorted(f"{k} {i}" for k, v in used.items() for i in v - known[k])


def broken_borrowed_icons(pack_dir, mods):
    """"chapter/quest: advancement shows item" for each quest that borrows an icon the game can't draw.

    A quest without an "icon" whose first task is an advancement shows that advancement's icon. Occultism uses a dummy
    item there whose model has a parent it never ships, so the book showed the missing-texture square."""
    quests = {}
    for f in sorted((pack_dir / "quests").glob("*.json")):
        for q in json.loads(f.read_text())["quests"]:
            if not q.get("icon") and (adv := q["tasks"][0].get("advancement")):
                quests.setdefault(adv, []).append(f"{f.stem}/{q['key']}")
    bad = []
    for jar in sorted(mods.glob("*.jar")):
        with zipfile.ZipFile(jar) as z:
            names = set(z.namelist())

            def load(name):
                return json.loads(z.read(name).decode("utf-8-sig"), strict=False)

            for adv, users in quests.items():
                ns, path = adv.split(":")
                if (name := f"data/{ns}/advancement/{path}.json") not in names:
                    continue
                item = load(name).get("display", {}).get("icon", {}).get("id", "")
                ins, _, ipath = item.partition(":")
                if (model := f"assets/{ins}/models/item/{ipath}.json") not in names:
                    continue  # another mod's item, or one with a built-in renderer
                pns, _, ppath = load(model).get("parent", "").partition(":")
                if pns == ins and f"assets/{pns}/models/{ppath}.json" not in names:
                    bad += [f"{u}: {adv} shows {item}" for u in users]
    return sorted(bad)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack", nargs="?", default="bones-ascension")
    ap.add_argument("--dir", default=None)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--boots", type=int, default=1, help="boot N times with a fresh world each time")
    ap.add_argument("--locate-timeout", type=int, default=1200, help="seconds allowed for all /locate commands")
    ap.add_argument("--no-locate", action="store_true", help="skip the locate.json structure check")
    a = ap.parse_args()

    # turn these into a normal exit, so boot_once's atexit kill runs and no JVM is left holding the port
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, lambda n, _: sys.exit(128 + n))

    pack_dir = ROOT / "packs" / a.pack
    pack = json.loads((pack_dir / "pack.json").read_text())
    work = pathlib.Path(a.dir or ROOT / "build" / f"{a.pack}-server").resolve()
    mods = work / "mods"
    mods.mkdir(parents=True, exist_ok=True)
    lock = open(work / ".boot_test.lock", "w")  # held until exit; a second run in the same dir would share the world
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(f"BUSY: another boot_test.py is already running in {work}")
        return 1

    # 1. NeoForge server
    nf = pack["loader_version"]
    if not (work / "run.sh").exists():
        inst = work / "installer.jar"
        inst.write_bytes(fetch(f"https://maven.neoforged.net/releases/net/neoforged/neoforge/{nf}/neoforge-{nf}-installer.jar"))
        subprocess.run(["java", "-jar", str(inst), "--install-server", str(work)], check=True,
                       stdout=subprocess.DEVNULL, cwd=work)  # cwd: keeps installer.jar.log out of the repo

    # 2. mods (server + both), hash-checked; stale jars removed
    want, errors = set(), []
    for f in sorted((pack_dir / "packwiz" / "mods").glob("*.pw.toml")):
        e = tomllib.loads(f.read_text())
        if e["side"] == "client":
            continue
        want.add(e["filename"])
        dest = mods / e["filename"]
        algo, expect = e["download"]["hash-format"], e["download"]["hash"]
        if dest.exists() and hashlib.new(algo, dest.read_bytes()).hexdigest() == expect:
            continue
        try:
            data = fetch(mod_url(e))
        except Exception as ex:
            errors.append(f"{f.name}: download failed: {ex}")
            continue
        if hashlib.new(algo, data).hexdigest() != expect:
            errors.append(f"{f.name}: hash mismatch")
            continue
        dest.write_bytes(data)
    for jar in mods.glob("*.jar"):
        if jar.name not in want:
            jar.unlink()
    if errors:
        print("DOWNLOAD FAIL\n  " + "\n  ".join(errors))
        return 1
    print(f"{len(want)} server-side mods in {mods}")
    if bad := missing_quest_ids(pack_dir, mods):
        print("QUEST ID FAIL (item/entity/advancement not defined by any server-side mod):\n  " + "\n  ".join(bad))
        return 1
    if bad := broken_borrowed_icons(pack_dir, mods):
        print("QUEST ICON FAIL (the advancement's icon has no model; give the quest its own \"icon\"):\n  " + "\n  ".join(bad))
        return 1

    # a call into a parent mod that no longer resolves boots fine and crashes when a player gets there
    known_links = log_errors.load_known(pack_dir / "known_errors.json", "links")
    bad, gone = log_errors.split_errors(link_check.check_dir(mods), known_links)
    for e in gone:
        print(f"  known broken link is gone, remove it from known_errors.json: {e['match']}")
    if bad:
        print("LINK FAIL (these crash when the code runs; see link_check.py):\n  " + "\n  ".join(b[:300] for b in bad))
        return 1
    print(f"links: every call into a parent mod resolves, except {len(known_links) - len(gone)} known")

    # 2b. overrides (config/, questbook): copy every non-mod index entry, as packwiz-installer would
    pw = pack_dir / "packwiz"
    idx = tomllib.loads((pw / "index.toml").read_text())
    n_over = 0
    # start from only what the pack ships, so the re-save check sees this version's files
    shutil.rmtree(work / "config" / "ftbquests" / "quests", ignore_errors=True)
    for entry in idx["files"]:
        if entry.get("metafile"):
            continue
        dest = work / entry["file"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((pw / entry["file"]).read_bytes())
        n_over += 1
    if n_over:
        print(f"{n_over} override files copied (config, quests)")

    # 3. run
    (work / "eula.txt").write_text("eula=true\n")
    props = work / "server.properties"
    if not props.exists():
        props.write_text("online-mode=false\nspawn-protection=0\nmax-players=1\nview-distance=4\nsimulation-distance=4\n")
    # /locate runs on the server thread; Twilight Forest's landmark search can take over a minute on a
    # slow CI runner and trip the 60 s watchdog (seen on #35 and #36). Allow 5 minutes per tick so a
    # real hang still crashes with a stack trace.
    props.write_text("\n".join([l for l in props.read_text().splitlines() if not l.startswith("max-tick-time=")]
                               + ["max-tick-time=300000"]) + "\n")
    (work / "user_jvm_args.txt").write_text(f"-Xms2G\n-Xmx{max(4, pack.get('recommended_ram_gb', 6) - 2)}G\n")
    for n in range(1, a.boots + 1):
        if a.boots > 1:
            print(f"--- boot {n}/{a.boots} ---")
        a.locate_now = n == 1  # locating once is enough; later boots only look for intermittent crashes
        fresh_world(work, props, locate_seed(a) if a.locate_now and load_locate(a) else None)
        if rc := boot_once(work, a, pack):
            return rc
    return 0


def quest_item_ids(pack_dir):
    """Every item and icon id in quests/*.json and quests/tables/*.json, minecraft: included, sorted."""
    used = set()
    for f in (pack_dir / "quests").rglob("*.json"):
        used |= set(re.findall(r'"(?:item|icon)": "([a-z0-9_.-]+:[a-z0-9_/.-]+)"', f.read_text()))
    return sorted(used)


def quest_entity_ids(pack_dir):
    """Every entity id in a "kill" task in quests/*.json, sorted."""
    used = set()
    for f in (pack_dir / "quests").rglob("*.json"):
        used |= set(re.findall(r'"kill"\s*:\s*"([a-z0-9_.-]+:[a-z0-9_/.-]+)"', f.read_text()))
    return sorted(used)


UNKNOWN_ENTITY_RE = re.compile(r"Invalid or unknown entity type '([a-z0-9_.-]+:[a-z0-9_/.-]+)'")


def unknown_entity(line):
    """The id in a console "Invalid or unknown entity type 'ns:id'" reply to an @e[type=...] selector, else None."""
    m = UNKNOWN_ENTITY_RE.search(line)
    return m[1] if m else None


UNKNOWN_ITEM_RE = re.compile(r"Unknown item '([a-z0-9_.-]+:[a-z0-9_/.-]+)'")


def unknown_item(line):
    """The id in a console "Unknown item 'ns:id'" reply to /give, else None."""
    m = UNKNOWN_ITEM_RE.search(line)
    return m[1] if m else None


def quest_item_failures(unknown, quest_ids):
    """The questbook ids among the console's Unknown item ids (datapacks and scripts log their own), sorted."""
    return sorted(set(unknown) & set(quest_ids))


CONFIG_FIX_RE = re.compile(r"Configuration file (.+?) is not correct\. Correcting")
CONFIG_LOOP_MIN = 5  # a file may be corrected once per load (first boot, world load); 5+ times means a loop

# Loops we know about and can't fix from the pack. Anything else fails the boot.
KNOWN_CONFIG_LOOPS = {
    # Evolved Mekanism 1.3.0-fix3: APT energyStorage/energyPerInput use define(name, Long); TOML reads them
    # back as Integer and the type check never passes. Every load corrects it once; in ~1 of 5 starts the FileWatcher
    # catches that write and it loops at ~2 rewrites per second (2026-12-15).
    "config/EvolvedMekanism/general.toml",
}


def config_loops(lines, limit=CONFIG_LOOP_MIN):
    """{config path: corrections} for every config file "corrected" at least `limit` times in these log lines."""
    counts = {}
    for line in lines:
        if m := CONFIG_FIX_RE.search(line):
            path = m[1].replace("\\", "/")
            k = re.search(r"(?:^|/)((?:server)?config/.+)$", path)
            key = k[1] if k else path
            counts[key] = counts.get(key, 0) + 1
    return {k: v for k, v in counts.items() if v >= limit}


def report_config_loops(fixes):
    """Print every config loop in these log lines; True if any is not in KNOWN_CONFIG_LOOPS."""
    loops = config_loops(fixes)
    for path, n in sorted(loops.items()):
        known = path in KNOWN_CONFIG_LOOPS
        print(f"{'  config loop (known, upstream bug)' if known else 'CONFIG LOOP FAIL'}: {path} corrected {n} times")
    return any(p not in KNOWN_CONFIG_LOOPS for p in loops)


class Deadline:
    """Calls on_expire(what, secs) if a phase of the boot takes too long; starting a phase ends the one before.

    A timer, not a check in the read loop: a silent server (a command that never answers) prints no lines."""

    def __init__(self, on_expire):
        self.on_expire, self.timer = on_expire, None

    def start(self, what, secs):
        self.cancel()
        self.timer = threading.Timer(secs, self.on_expire, (what, secs))
        self.timer.daemon = True
        self.timer.start()

    def cancel(self):
        if self.timer:
            self.timer.cancel()


def boot_once(work, a, pack):
    for crash in (work / "crash-reports").glob("*.txt") if (work / "crash-reports").exists() else []:
        crash.unlink()

    start, secs = time.time(), 0
    proc = subprocess.Popen(["bash", "run.sh", "nogui"], cwd=work, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                            start_new_session=True)  # own process group: killing run.sh alone leaves the JVM running

    timed_out = threading.Event()

    def kill(what, limit):
        timed_out.set()
        print(f"TIMEOUT: killed the server, {what} took more than {limit} s")
        os.killpg(proc.pid, signal.SIGKILL)

    atexit.register(lambda: proc.poll() is None and os.killpg(proc.pid, signal.SIGKILL))  # Ctrl-C no longer reaches it
    deadline = Deadline(kill)
    deadline.start("booting and the in-game checks", a.timeout)
    tail, done, notable = [], False, []
    locate = load_locate(a) if getattr(a, "locate_now", False) else []
    queue, loc_start = LocateQueue(locate), None
    live = LiveChecks(load_live(a.pack))

    def after_live():
        """Start the locates, or stop the server when there are none."""
        nonlocal loc_start
        if locate:
            loc_start = time.time()
            # the read loop ends them at locate_timeout; this one is for a server that went silent, or hangs on "stop"
            deadline.start("the locates", a.locate_timeout + queue.per_locate)
        proc.stdin.write(queue.next_command() or "stop\n")
        proc.stdin.flush()

    pat = re.compile(r"(ERROR|FATAL|Exception|Missing or unsupported mandatory dependencies|Mod loading error)")
    quest_lines, unknown, unknown_ents, fixes, data_errors = [], set(), set(), [], []
    known_errors = log_errors.load_known(ROOT / "packs" / a.pack / "known_errors.json")
    for line in proc.stdout:
        if msg := log_errors.data_error(line):
            data_errors.append(msg)
        if "is not correct. Correcting" in line:
            fixes.append(line)
        if bad := unknown_item(line):
            unknown.add(bad)
        if bad := unknown_entity(line):
            unknown_ents.add(bad)
        tail = (tail + [line.rstrip()])[-60:]
        if "Loaded" in line and "chapter groups" in line:
            quest_lines.append(line.rstrip())
        elif re.search(r"failed to (load|read)|Unknown item|can't read lang", line, re.I) and len(quest_lines) < 40:
            quest_lines.append(line.rstrip())
        if pat.search(line) and len(notable) < 80:
            notable.append(line.rstrip())
        if done and not live.done:
            if cmd := live.feed(line):
                proc.stdin.write(cmd)
                proc.stdin.flush()
            elif live.done:
                after_live()
        if loc_start and not queue.done and queue.overdue():
            queue.skip()
            proc.stdin.write(queue.next_command() or "stop\n")
            proc.stdin.flush()
        if loc_start and queue.feed(line):
            proc.stdin.write(queue.next_command() or "stop\n")
            proc.stdin.flush()
            if queue.done:
                print(f"  locate: {len(queue.found)} structures answered in {time.time() - loc_start:.0f}s")
        if not done and re.search(r"Done \(\d", line):
            done = True
            secs = time.time() - start
            # Live registry check: an id with a model or lang key in its jar can still be unregistered
            # (cookingforblockheads:fridge is only white_fridge..black_fridge). /give answers "Unknown item".
            for iid in quest_item_ids(ROOT / "packs" / a.pack):
                proc.stdin.write(f"give @a {iid}\n")
            # Kill tasks: the selector parser rejects an unregistered type without summoning anything.
            for eid in quest_entity_ids(ROOT / "packs" / a.pack):
                proc.stdin.write(f"execute if entity @e[type={eid},limit=1]\n")
            if cmd := live.start():
                proc.stdin.write(cmd)
                proc.stdin.flush()
            else:
                after_live()
        if loc_start and not queue.done and time.time() - loc_start > a.locate_timeout:
            queue.expire()
            proc.stdin.write("stop\n")
            proc.stdin.flush()
    proc.wait()
    deadline.cancel()
    if timed_out.is_set():  # even after Done: a server that hangs on "stop" did not pass
        print(f"BOOT FAIL  {a.pack} {pack['version']}: {'ran out of time after' if done else 'never reached'} Done\n--- last lines ---\n" + "\n".join(tail))
        if done:
            locate_report(locate, queue.found, locate_max(a))
        return 1

    if done:
        print(f"BOOT OK  {a.pack} {pack['version']}: dedicated server reached Done in {secs:.0f}s")
        for l in quest_lines:
            print(f"  quests: {l}")
        if notable:
            print(f"  ({len(notable)} ERROR/Exception lines logged; see {work}/logs/latest.log)")
        loop_fail = report_config_loops(fixes)
        data_fail = log_errors.report(data_errors, known_errors)
        items, ents = quest_item_ids(ROOT / "packs" / a.pack), quest_entity_ids(ROOT / "packs" / a.pack)
        bad_items, bad_ents = quest_item_failures(unknown, items), quest_item_failures(unknown_ents, ents)
        if bad_items:
            print("QUEST ID FAIL (the live item registry says Unknown item; /give with each questbook id):\n  "
                  + "\n  ".join(bad_items))
        if bad_ents:
            print("QUEST ID FAIL (the live entity registry says unknown entity type; kill tasks):\n  "
                  + "\n  ".join(bad_ents))
        if bad_items or bad_ents or loop_fail or data_fail:
            return 1
        print(f"  items: all {len(items)} questbook item ids are registered")
        print(f"  entities: all {len(ents)} questbook kill-task entity ids are registered")
        if bad_live := live_errors(live):
            print("LIVE CHECK FAIL (packs/<name>/live.json):\n  " + "\n  ".join(bad_live))
            return 1
        if live.checks:
            print(f"  live: all {len(live.checks)} in-game checks passed")
        return kubejs_check(work) or quest_resave_check(work, a.pack) or locate_report(locate, queue.found, locate_max(a))
    print(f"BOOT FAIL  {a.pack} {pack['version']} (exit {proc.returncode})")
    report_config_loops(fixes)
    print("--- notable lines ---\n" + "\n".join(notable[:40]))
    print("--- last lines ---\n" + "\n".join(tail))
    for crash in sorted((work / "crash-reports").glob("*.txt")) if (work / "crash-reports").exists() else []:
        print(f"--- {crash.name} ---\n" + "\n".join(crash.read_text().splitlines()[:60]))
    return 1


LOCATE_RE = re.compile(
    r"The nearest (?P<ok>#?[a-z0-9_.-]+:[a-z0-9_/.-]+)(?: \([^)]*\))? is at .*?\((?P<dist>\d+) blocks away\)"
    r"|Could not find a (?:structure|biome) of type \"(?P<nf>[^\"]+)\""
    r"|There is no structure with type \"(?P<bad>[^\"]+)\""
    r"|Can't find (?:element|tag) '(?P<badbiome>[^']+)'")  # /locate biome checks the id while parsing

# Only errors the locate itself can cause: the /give and entity checks are written just before the first locate,
# so their parse errors ("Incorrect argument", "Unknown item") arrive while it is in flight.
LOCATE_ERR_RE = re.compile(r"Unknown dimension|An unexpected error occurred trying to execute")


class LocateQueue:
    """Sends the locate.json checks (structures, and biomes as "biome:ns:id") one at a time.

    The server runs every queued console command in the same tick, so writing all of them at once made one
    tick as long as all the locates together. On 2026-12-18 that was 300 s (the Cataclysm cursed pyramid alone
    took 91 s), the watchdog (max-tick-time) killed the server, and the last four never answered. One locate in
    flight gives each its own tick.

    The lag still added up: after a long tick the server owes the lost time, and the watchdog measures that debt, not
    one tick. On 2026-12-24 35 locates of at most 90 s each reached 300 s together and it killed the server. A sprint
    writes the debt off, so every locate is followed by a one-tick sprint and the next one waits for it."""

    def __init__(self, locate, per_locate=300, now=time.time):
        self.todo, self.current, self.found = list(locate), None, {}
        self.per_locate, self.now, self.sent = per_locate, now, 0
        self.cooling = False  # answered, waiting for its sprint

    def next_command(self):
        """The console line for the next locate, or None when every one was sent."""
        if not self.todo:
            self.current = None
            return None
        dim, self.current = self.todo.pop(0)
        self.sent, self.cooling = self.now(), False
        kind = "biome" if self.current.startswith("biome:") else "structure"  # "biome:ns:id"
        return f"execute in {dim} run locate {kind} {self.current.removeprefix('biome:')}\ntick sprint 1\n"

    def feed(self, line):
        """Record line if it answers the locate in flight; True when the next command can go out. With one locate in flight, a
        command error (unknown dimension, exception) can only be its answer, so it counts too."""
        if self.cooling and "Sprint completed" in line:
            self.cooling = False
            return True
        if self.current is None:
            return False
        if m := LOCATE_RE.search(line):
            if (m["ok"] or m["nf"] or m["bad"] or m["badbiome"]) != self.current.removeprefix("biome:"):
                return False
            self.found[self.current] = (f"{m['dist']} blocks" if m["ok"] else "NOT FOUND" if m["nf"] else "UNKNOWN ID")
        elif LOCATE_ERR_RE.search(line):
            self.found[self.current] = "COMMAND ERROR"
        else:
            return False
        self.current = None
        self.cooling = bool(self.todo)
        return not self.cooling

    def overdue(self):
        """True when the locate in flight has had more than per_locate seconds."""
        return self.current is not None and self.now() - self.sent > self.per_locate

    def skip(self):
        """Give up on the locate in flight (TIMEOUT); the caller sends the next one."""
        self.found[self.current] = "TIMEOUT"
        self.current = None

    @property
    def done(self):
        return self.current is None and not self.todo

    def expire(self):
        for sid in ([self.current] if self.current else []) + [sid for _, sid in self.todo]:
            self.found[sid] = "TIMEOUT"
        self.current, self.todo = None, []


LIVE_ERR_RE = re.compile(r"<--\[HERE\]|That position is not loaded|An unexpected error occurred trying to execute")


class LiveChecks:
    """Runs the pack's live.json checks one at a time: build something in the world, let it tick, test it.

    A jar scan can't see that Almost Unified, a tag or a KubeJS gate broke a recipe or a multiblock (the bronze
    Automaton, 2026-12-23). A check is {"name", "why"} plus either
      "commands": [...] and "test": "if entity ..." (an execute condition), or
      "craft": [9 item ids or null] and "result": item id, crafted in a vanilla Crafter.
    "expect": false means it must NOT happen; null accepts either answer (the test only proves that its ids exist). {x} {y} {z} is the check's own spot in the
    sky, one above a stone floor. "tick sprint" answers when its ticks are done, so there are no timers;
    after each sprint the test is asked again, up to TEST_TRIES times. A "say" marks where each check's output starts:
    the console still holds answers to earlier commands."""

    def __init__(self, checks):
        self.checks, self.i, self.state, self.error, self.results = checks, -1, "idle", None, {}

    LOAD_TRIES, TEST_TRIES = 1000, 10

    def _next(self):
        self.i, self.error, self.tries = self.i + 1, None, 0
        if self.i >= len(self.checks):
            self.state = "done"
            return None
        self.state = "start"
        # forceload returns while the chunk's neighbours are still generating on other threads, and things built there
        # stay frozen (8 of 12 checks failed that way on 2026-12-24). "if loaded" still says yes before block ticks
        # run, and sprinting only passes game time. So drop a block of sand and build once it has fallen.
        return f"say bones-live start {self.checks[self.i]['name']}\nforceload add {self._x()} 8\n" + self._at(self.LOADED)

    LOADED = "execute if loaded {x} {y} {z}\n"

    def _canary(self):
        return f"{self._x() - 4} 258 4"

    def _fell(self):
        return f"execute if block {self._canary()} minecraft:air\n"

    def _build(self):
        c, x = self.checks[self.i], self._x()
        if "craft" in c:
            items = [f'{{Slot:{n}b,id:"{i}",count:1}}' for n, i in enumerate(c["craft"]) if i]
            cmds = [f"setblock {{x}} 252 {{z}} minecraft:crafter[orientation=down_north]{{Items:[{','.join(items)}]}}"]
            # the crafter drops an unknown item id without a word, so count what arrived before powering it
            then = self._at(f"execute if data block {{x}} 252 {{z}} Items[{len(items) - 1}]\n")
        else:
            cmds, then = c["commands"], self._sprint()
        # the world outlives a run: clear the old build and its mobs and items, or they pass a broken check
        cmds = [f"fill {x - 4} 249 4 {x + 4} 249 12 minecraft:stone", f"fill {x - 4} 250 4 {x + 4} 258 12 minecraft:air",
                "execute positioned {x} {y} {z} run kill @e[type=!minecraft:player,distance=..12]"] + cmds
        cmds = [self._at(m) for m in cmds]
        return "\n".join(cmds) + "\n" + then

    def _sprint(self):
        return f"tick sprint {self.checks[self.i].get('ticks', 40)}\n"

    def _x(self):
        return 16 * self.i + 8  # the middle of the check's own chunk

    def _at(self, cmd):
        return cmd.replace("{x}", str(self._x())).replace("{y}", "250").replace("{z}", "8")

    def _test(self):
        c = self.checks[self.i]
        cond = c.get("test") or ("if entity @e[type=minecraft:item,x={x},y={y},z={z},distance=..5,"
                                 f'nbt={{Item:{{id:"{c["result"]}"}}}}]')
        return f"say bones-live test {c['name']}\nexecute {self._at(cond)}\n"

    start = _next

    @property
    def done(self):
        return self.state == "done"

    def feed(self, line):
        """Take one console line; the commands to send next, or None."""
        if self.state in ("idle", "done"):
            return None
        c = self.checks[self.i]
        if self.state == "start" and f"bones-live start {c['name']}" in line:
            self.state = "load"
        elif self.state in ("load", "sand") and (m := re.search(r"Test (passed|failed)", line)):
            if m[1] == "failed":
                self.tries += 1
                return self._finish("chunk never loaded") if self.tries >= self.LOAD_TRIES else "tick sprint 20\n"
            if self.state == "load":
                self.state = "sand"
                # a random world can have a mountain or a floating ship right under it (CI, 2026-12-27)
                x = self._x() - 4
                return (f"fill {x} 250 4 {x} 257 4 minecraft:air\nsetblock {self._canary()} minecraft:sand\n"
                        + self._fell())
            self.state, self.tries = "stock" if "craft" in c else "sprint", 0
            return self._build()
        elif self.state in ("load", "sand") and "Sprint completed" in line:
            return self._at(self.LOADED) if self.state == "load" else self._fell()
        elif self.state == "stock" and (m := re.search(r"Test (passed|failed)", line)):
            if m[1] == "failed":
                return self._finish("an ingredient id does not exist")
            self.state = "sprint"
            return self._at("setblock {x} 253 {z} minecraft:redstone_block\n") + self._sprint()
        elif self.state != "start" and LIVE_ERR_RE.search(line):
            self.error = self.error or line.split("]: ", 1)[-1].strip()
            if self.state == "answer":  # the test itself did not parse, so no "Test ..." line will come
                return self._finish("COMMAND ERROR: " + self.error)
        elif self.state == "sprint" and "Sprint completed" in line:
            self.state = "test"
            return self._test()
        elif self.state == "test" and f"bones-live test {c['name']}" in line:
            self.state = "answer"
        elif self.state == "answer" and (m := re.search(r"Test (passed|failed)", line)):
            if self.error:
                return self._finish("COMMAND ERROR: " + self.error)
            want = c.get("expect", True)
            if want is None:
                return self._finish("ok")
            if m[1] == "passed":
                return self._finish("ok" if want else "it happened, but must not")
            # some builds take a while (a mob waking up), so one "no" proves nothing
            self.tries += 1
            if self.tries < self.TEST_TRIES:
                self.state = "sprint"
                return self._sprint()
            return self._finish("the test failed" if want else "ok")
        return None

    def _finish(self, result):
        self.results[self.checks[self.i]["name"]] = result
        return self._next()


def live_errors(live):
    """One line per live check that did not end "ok"."""
    return [f"{c['name']}: {live.results.get(c['name'], 'no answer')}" for c in live.checks
            if live.results.get(c["name"]) != "ok"]


def load_live(pack_name):
    f = ROOT / "packs" / pack_name / "live.json"
    return json.loads(f.read_text())["checks"] if f.exists() else []


def load_locate(a):
    f = ROOT / "packs" / a.pack / "locate.json"
    if a.no_locate or not f.exists():
        return []
    return [(dim, sid) for dim, ids in json.loads(f.read_text()).items() if not dim.startswith("_") for sid in ids]


def locate_seed(a):
    f = ROOT / "packs" / a.pack / "locate.json"
    return json.loads(f.read_text()).get("_seed") if f.exists() else None


def fresh_world(work, props, seed):
    """Delete the last run's world and set the seed for the next one: level-seed only counts when a world is created."""
    shutil.rmtree(work / "world", ignore_errors=True)
    set_seed(props, seed)


def set_seed(props, seed):
    """Pin level-seed for the locate boot so _max_distance is checked on the same world every run; other boots stay random."""
    lines = [l for l in props.read_text().splitlines() if not l.startswith("level-seed=")]
    if seed is not None:
        lines.append(f"level-seed={seed}")
    props.write_text("\n".join(lines) + "\n")


def locate_max(a):
    f = ROOT / "packs" / a.pack / "locate.json"
    return json.loads(f.read_text()).get("_max_distance") if f.exists() else None


def locate_report(locate, found, max_dist=None):
    """Print where each listed structure was found; fail on unknown, not found, timeout or farther than max_dist."""
    if not locate:
        return 0
    bad, dims = [], {}
    for dim, sid in locate:
        res = found.get(sid, "NO ANSWER")
        dims.setdefault(dim, [0, 0])[1] += 1
        dims[dim][0] += res.endswith("blocks")
        far = max_dist and res.endswith("blocks") and int(res.split()[0]) > max_dist
        print(f"  locate: {sid:<48} {dim.split(':')[1]:<10} {res}{'  (TOO FAR)' if far else ''}")
        if not res.endswith("blocks"):
            bad.append(f"{sid} ({dim}): {res}")
        elif far:
            bad.append(f"{sid} ({dim}): {res}, more than _max_distance {max_dist}")
    ok = sum(a for a, _ in dims.values())
    print(f"  locate: {ok}/{len(locate)} found, expected from locate.json; per dimension: "
          + ", ".join(f"{d.split(':')[1]} {a}/{b}" for d, (a, b) in dims.items()))
    if bad:
        print("LOCATE FAIL:\n  " + "\n  ".join(bad))
        return 1
    return 0


def quest_resave_check(work, pack_name):
    """Fail if FTB Quests left questbook files after shutdown that the pack doesn't ship.

    FTB Quests re-saves the book on stop; a file it can't take as-is (bad file
    name, unknown field) comes back as a second copy with a new id, which a
    player would then load twice (the 0.27.0 boss-bounty bug).
    """
    qdir = work / "config" / "ftbquests" / "quests"
    shipped = ROOT / "packs" / pack_name / "overrides" / "config" / "ftbquests" / "quests"
    if not qdir.exists() or not shipped.exists():
        return 0
    have = {p.relative_to(qdir).as_posix() for p in qdir.rglob("*.snbt")}
    ship = {p.relative_to(shipped).as_posix() for p in shipped.rglob("*.snbt")}
    extra = sorted(have - ship)
    if extra:
        print("QUEST RESAVE FAIL: FTB Quests wrote files the pack doesn't ship:\n  " + "\n  ".join(extra))
        return 1
    print(f"  quests: re-save check ok ({len(ship)} shipped files, no extras)")
    return 0


def kubejs_check(work):
    """Fail if our KubeJS server scripts errored, while loading or later in an event, or any recipe they add failed to build."""
    log = work / "logs" / "kubejs" / "server.log"
    if not log.exists():
        return 0
    bad = 0
    for line in log.read_text(errors="replace").splitlines():
        m = re.search(r"Loaded \d+/\d+ KubeJS server scripts .* with (\d+) errors", line)
        r = re.search(r"Added \d+ recipes, removed \d+ recipes.* with (\d+) failed recipes", line)
        if m or r:
            print(f"  kubejs: {line.split('] ', 2)[-1]}")
            bad += int((m or r).group(1))
        elif "] [ERROR] " in line:  # an error inside an event is not in the "Loaded" count
            print(f"  kubejs: {line[:300]}")
            bad += 1
    if bad:
        print(f"KUBEJS FAIL: {bad} script errors or failed recipes; see {log}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

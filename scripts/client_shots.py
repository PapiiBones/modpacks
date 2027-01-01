#!/usr/bin/env python3
"""Play the pack for real and screenshot a tour of it.

Usage: python3 scripts/client_shots.py [pack-name] [--out DIR] [--only NAME[,NAME]] [--keep]
                                       [--batch N] [--reprobe] [--part N/M]

--part 2/3 takes the second third of the tour (the full one runs for hours).

Needs a server dir prepared by scripts/boot_test.py (build/<pack>-server, mods
already downloaded), Java 21, Xvfb, ImageMagick and `pip install portablemc python-xlib`.

1. Installs the NeoForge client with portablemc into build/pmc (cached).
2. Fills build/<pack>-client/mods with every client and "both" jar from the
   committed packwiz files (hash-checked) and copies the overrides.
3. Starts the dedicated server (offline mode, player "Bones" opped) and the
   client in a virtual display (Mesa llvmpipe, no GPU needed), joined to it.
4. Walks packs/<pack>/shots.json: each stop runs server console commands
   (tp, time...) then waits and grabs the screen. A stop with "locate":
   "[dim@]structure" (or "[dim@]biome:id") uses the nearest one (all are located before the client
   joins, because /locate can stall the server past the client's keep-alive);
   {x} and {z} in its commands become its position. "sleep N" as a command waits N seconds (chunk generation).
   A located stop with "probe": R also finds the structure's real top before the client joins: it samples
   the world_surface height every 8 blocks within R of {x} {z} and fills {tx} {ty} {tz} with the most solid
   of the 24 highest columns that floats (air 20-40 blocks below; then solid just below, then height). A floating structure's /locate point is a corner at an unknown height; aim its camera at this.
   "probe_offset": [dx, dz] moves the probe's centre from the /locate point (a structure placed from its
   corner, like Sky Village, has its middle half the template away).
   Every stop starts in spectator mode.
   "click" as a command right-clicks what the player looks at, so a stop can play a quest step: put the player in
   survival, tp it to face the target, then click. "hold w 5" keeps a key down for 5 seconds ("hold w+space 5" two
   of them), to drive or glide. "expect": [conditions] are execute conditions ("if entity ...")
   that must hold afterwards; one that never does makes the tour exit 1. "third_person": true shows the player.
   Probe results are kept in packs/<pack>/probe-cache.json (commit it); --reprobe ignores it.
   The client restarts every --batch stops, and once more if it dies at a stop, so a long tour fits in RAM.
5. Saves <out>/NN-name.jpg and <out>/index.md (caption per shot).

Memory: client and server together reach 14 GB. A 15 GB container without swap loses the client to the OOM killer
(2026-12-24); add some first: fallocate -l 6G FILE && chmod 600 FILE && mkswap FILE && swapon FILE.

The tour is driven from the server console; only "click" and "hold" steps send real input. The
player is in spectator mode so it can't die or fall mid-tour.
"""
import signal, argparse, datetime, fcntl, hashlib, importlib.util, json, os, pathlib, queue, re, shutil, subprocess, sys, threading, time, tomllib

from boot_test import fetch, mod_url

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLAYER = "Bones"
RES = "1280x720"

OPTIONS = """renderDistance:5
simulationDistance:4
guiScale:2
fov:0.25
pauseOnLostFocus:false
onboardAccessibility:false
skipMultiplayerWarning:true
joinedFirstServer:true
tutorialStep:none
narrator:0
soundCategory_master:0.0
hideServerAddress:true
"""


class Proc:
    """A child process whose output lines are kept and searchable."""

    def __init__(self, cmd, cwd, env=None, log=None):
        self.p = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True, bufsize=1, errors="replace",
                                  start_new_session=True)  # own process group, so stop() reaches its children
        self.lines, self.q, self.log = [], queue.Queue(), open(log, "w") if log else None
        threading.Thread(target=self._pump, daemon=True).start()

    def _pump(self):
        for line in self.p.stdout:
            self.lines.append(line)
            self.q.put(line)
            if self.log:
                self.log.write(line)
                self.log.flush()

    def send(self, cmd):
        self.p.stdin.write(cmd + "\n")
        self.p.stdin.flush()

    def wait_for(self, pattern, timeout, since=0):
        """Return the first match of pattern in lines[since:] within timeout seconds, else None."""
        rx, end, i = re.compile(pattern), time.time() + timeout, since
        while time.time() < end:
            while i < len(self.lines):
                if m := rx.search(self.lines[i]):
                    return m
                i += 1
            if self.p.poll() is not None:
                return None
            time.sleep(0.5)
        return None

    def stop(self, cmd=None, grace=60):
        if self.p.poll() is None and cmd:
            try:
                self.send(cmd)
                self.p.wait(grace)
            except Exception:
                pass
        # portablemc starts Minecraft as a child; killing only the wrapper left the JVM running (2026-12-14)
        try:
            os.killpg(self.p.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        self.p.wait()


def installs_by_default(entry):
    """True if packwiz-installer puts this .pw.toml entry on a client without the player ticking a box."""
    opt = entry.get("option", {})
    return entry["side"] != "server" and (not opt.get("optional") or bool(opt.get("default")))


def client_mods(pack_dir, mods):
    want, errors = set(), []
    mods.mkdir(parents=True, exist_ok=True)
    for f in sorted((pack_dir / "packwiz" / "mods").glob("*.pw.toml")):
        e = tomllib.loads(f.read_text())
        if not installs_by_default(e):
            continue
        want.add(e["filename"])
        dest = mods / e["filename"]
        algo, expect = e["download"]["hash-format"], e["download"]["hash"]
        if dest.exists() and hashlib.new(algo, dest.read_bytes()).hexdigest() == expect:
            continue
        try:
            data = fetch(mod_url(e))
        except Exception as ex:
            errors.append(f"{f.name}: {ex}")
            continue
        if hashlib.new(algo, data).hexdigest() != expect:
            errors.append(f"{f.name}: hash mismatch")
            continue
        dest.write_bytes(data)
    for jar in mods.glob("*.jar"):
        if jar.name not in want:
            jar.unlink()
    return want, errors


def copy_overrides(pack_dir, work):
    pw = pack_dir / "packwiz"
    for entry in tomllib.loads((pw / "index.toml").read_text())["files"]:
        if not entry.get("metafile"):
            dest = work / entry["file"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((pw / entry["file"]).read_bytes())


def grab(display, path):
    raw = path.with_suffix(".png")
    subprocess.run(["import", "-display", display, "-window", "root", str(raw)], check=True)
    subprocess.run(["convert", str(raw), "-quality", "82", str(path)], check=True)
    raw.unlink()


def rmse(a, b):
    """Normalized RMSE between two images (0 = identical), or None if either is missing."""
    if not (a and b and a.exists() and b.exists()):
        return None
    r = subprocess.run(["compare", "-metric", "RMSE", str(a), str(b), "null:"], capture_output=True, text=True)
    m = re.search(r"\(([\d.e+-]+)\)", r.stderr)
    return float(m.group(1)) if m else None


def same_screen(a, b, limit=0.02):
    """True when two shots are nearly identical (normalized RMSE below limit): the client hadn't redrawn yet."""
    d = rmse(a, b)
    return d is not None and d < limit


# Mean edge strength of the lower 60% of a frame (the top band holds the minimap and biome titles).
# Measured on 12-12..12-14: a plain sky 0.0019, the 12-12 fogged snow shot 0.0004, the flattest real
# shot (sandstorm) 0.0137, night-sky stops 0.018-0.022, End/void stops 0.017-0.037.
# A frame below BLANK_EDGE shows nothing: chunks not drawn yet.
BLANK_EDGE = 0.005


def edge_mean(path):
    """Mean edge strength of the lower 60% of an image, or None if it is missing or unreadable."""
    if not (path and path.exists()):
        return None
    r = subprocess.run(["convert", str(path), "-gravity", "south", "-crop", "100%x60%+0+0", "+repage",
                        "-resize", "640x", "-colorspace", "Gray", "-edge", "1", "-format", "%[fx:mean]", "info:"],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def looks_blank(edges, limit=BLANK_EDGE):
    """True when a frame's edge_mean says nothing is drawn (empty sky, fog, an undrawn world)."""
    return edges is not None and edges < limit


SETTLE_LIMIT, SETTLE_GAP = 0.08, 15


def settle(display, path, tries=3):
    """Regrab until two grabs SETTLE_GAP s apart differ by less than SETTLE_LIMIT.

    A big change between grabs means chunks were still arriving (a half-drawn ship hull). Keeps the last grab.
    Returns the list of measured differences.
    """
    diffs = []
    for _ in range(tries):
        time.sleep(SETTLE_GAP)
        nxt = path.with_name(path.stem + "-next.jpg")
        grab(display, nxt)
        d = rmse(path, nxt)
        nxt.replace(path)
        diffs.append(d)
        if d is None or d < SETTLE_LIMIT:
            break
    return diffs


def solid_below(srv, dim, x, y, z):
    """True if the block at (x, y, z) in dim is not air (asks the server console)."""
    mark = len(srv.lines)
    srv.send(f"execute in {dim} unless block {x} {y} {z} minecraft:air")
    m = srv.wait_for(r"Test (passed|failed)", 10, mark)
    return bool(m and m.group(1) == "passed")


NEAR, FAR = (1, 3, 6, 10), (20, 30, 40)


def column_score(is_solid, x, y, z):
    """(floats, solid just below, height) for the column topped at (x, y, z); higher is a better camera target.

    solid: how many of the 4 blocks 1-10 below the top are solid (a building, not a stray block).
    floats: how many of the 3 blocks 20-40 below are air (a floating structure, not a mountain), counted
    only when the top is a structure (2+ solid just below): a lone block in the sky is not a target.
    """
    solid = sum(is_solid(x, y - d, z) for d in NEAR)
    floats = sum(not is_solid(x, y - d, z) for d in FAR) if solid >= 2 else 0
    return floats, solid, y


def pick_top(cols, is_solid, candidates=24):
    """The best camera target among the `candidates` highest (x, y, z) columns, or None (see column_score)."""
    top = sorted(cols, key=lambda c: -c[1])[:candidates]
    return max(top, key=lambda c: column_score(is_solid, *c), default=None)


def probe_top(srv, dim, x, z, r, step=8, candidates=24):
    """Top of the most solid high column within r blocks of (x, z) in dim, as (x, y, z), or None.

    Forceloads the area, waits for generation, then drops a marker on each sampled column and reads its
    position back from the console. The `candidates` highest columns are scored first by open air 20-40
    blocks below their top (floating, not a mountain: the 2026-12-11 miss; a lone block never counts as
    floating), then by how many of 4 blocks just below the top are solid (a building, not a lone block: the
    2026-12-10 miss), then by height. The scoring is pick_top/column_score, tested in test_probe.py. Run it before the client joins (chunk
    generation can stall the server).
    """
    srv.send(f"execute in {dim} run forceload add {x - r} {z - r} {x + r} {z + r}")
    time.sleep(45)
    cols = []
    for dx in range(-r, r + 1, step):
        for dz in range(-r, r + 1, step):
            mark = len(srv.lines)
            srv.send(f"execute in {dim} positioned {x + dx} 0 {z + dz} positioned over world_surface "
                     "run summon minecraft:marker ~ ~ ~ {Tags:[\"bprobe\"]}")
            srv.send(f"execute in {dim} run data get entity @e[type=minecraft:marker,tag=bprobe,limit=1] Pos")
            m = srv.wait_for(r"entity data: \[(-?[\d.]+)d, (-?[\d.]+)d, (-?[\d.]+)d\]", 20, mark)
            srv.send(f"execute in {dim} run kill @e[type=minecraft:marker,tag=bprobe]")
            if m:
                cols.append((x + dx, int(float(m.group(2))), z + dz))
    best = pick_top(cols, lambda bx, by, bz: solid_below(srv, dim, bx, by, bz), candidates)
    srv.send(f"execute in {dim} run forceload remove {x - r} {z - r} {x + r} {z + r}")
    if best:
        floats, solid, _ = column_score(lambda bx, by, bz: solid_below(srv, dim, bx, by, bz), *best)
        print(f"    probe: {len(cols)} columns, picked {best}: {floats}/3 air 20-40 below, {solid}/4 solid just below")
    return best


def pregenerate(srv, dim, x, z, r, timeout=90):
    """Generate the square within r blocks of (x, z) while nobody is connected, as probe_top does on a cache miss.

    The world is new on every tour; generating it under a connected client can stall the server and time it out."""
    srv.send(f"execute in {dim} run forceload add {x - r} {z - r} {x + r} {z + r}")
    corners, end = [(x + dx, z + dz) for dx in (-r, r) for dz in (-r, r)], time.time() + timeout
    while corners and time.time() < end:
        mark = len(srv.lines)
        srv.send(f"execute in {dim} if loaded {corners[0][0]} 64 {corners[0][1]}")
        m = srv.wait_for(r"Test (passed|failed)", 60, mark)
        if m and m.group(1) == "passed":
            corners.pop(0)
        else:
            time.sleep(1)
    srv.send(f"execute in {dim} run forceload remove {x - r} {z - r} {x + r} {z + r}")


def probe_key(seed, dim, sid, at, offset, r):
    """Cache key for one probe. The /locate point is part of it, so a worldgen change that moves the structure misses."""
    return f"{seed} {dim}@{sid} at {at[0]},{at[1]} offset {offset[0]},{offset[1]} r{r}"


def load_cache(path):
    return {k: tuple(v) for k, v in json.loads(path.read_text()).items()} if path.exists() else {}


def save_cache(path, cache):
    body = ",\n".join(f"  {json.dumps(k)}: {json.dumps(list(v))}" for k, v in sorted(cache.items()))
    path.write_text("{\n" + body + "\n}\n")


def needs_restart(taken, batch):
    """True when the client has done a full batch of stops (batch 0: never restart)."""
    return batch > 0 and taken >= batch


def part_of(stops, part):
    """The Nth of M even, consecutive slices of stops for part "N/M"."""
    m = re.fullmatch(r"(\d+)/(\d+)", part)
    if not m or not 1 <= int(m[1]) <= int(m[2]):
        raise ValueError(f"--part wants N/M with N from 1 to M, not {part!r}")
    n, of = int(m[1]), int(m[2])
    return stops[len(stops) * (n - 1) // of:len(stops) * n // of]


def default_out(shots_dir, day, part=None):
    """The folder of a day's tour. Each part has its own: they all number from 01 and write an index.md."""
    return shots_dir / day.isoformat() / (f"part-{part.replace('/', '-of-')}" if part else "")


def for_player(command):
    """The command with a bare @p as the tour player's name (the console has no nearest player); @p[...] stays."""
    return re.sub(r"@p(?!\[)", PLAYER, command)


def passes(srv, condition, tries=10, gap=2):
    """True once the execute condition ("if entity ...") holds on the server; asked up to `tries` times."""
    for i in range(tries):
        mark = len(srv.lines)
        srv.send(f"execute {condition}")
        m = srv.wait_for(r"Test (passed|failed)|<--\[HERE\]", 20, mark)
        if m and m.group(1) == "passed":
            return True
        if m and not m.group(1):
            print(f"  not a valid condition: {m.string.strip()[-120:]}")
            return False
        time.sleep(gap)
    return False


def hold_args(command):
    """(keys, seconds) of a "hold w 5" or "hold w+space 5" step; None for any other command."""
    word, *args = command.split()
    if word != "hold":
        return None
    if len(args) != 2 or not all(keys := args[0].split("+")) or not 0 < (secs := float(args[1])) <= 60:
        raise ValueError(f'bad step "{command}": want "hold KEY[+KEY] SECONDS", at most 60 s')
    return keys, secs


def press(display, key=None, secs=0.15):
    """One press of a key (an X keysym name such as "F5", or a list held together for `secs`), or a right-click
    without one, in the game window.
    A real X input event: the server console can't use an item."""
    from Xlib import X, XK, display as xdisplay
    from Xlib.ext import xtest
    d = xdisplay.Display(display)
    try:
        # no window manager here, so nobody gives the game the focus it needs to take the mouse
        wins = [w for w in d.screen().root.query_tree().children if w.get_attributes().map_state == X.IsViewable]
        if wins:
            wins[-1].set_input_focus(X.RevertToParent, X.CurrentTime)
            d.sync()
        keys = [key] if isinstance(key, str) else key
        codes = [d.keysym_to_keycode(XK.string_to_keysym(k)) for k in keys] if keys else [3]
        if not all(codes):
            raise ValueError(f"unknown key in {keys}")
        for event, pause in zip((X.KeyPress, X.KeyRelease) if keys else (X.ButtonPress, X.ButtonRelease), (secs, 0.15)):
            for code in codes:
                xtest.fake_input(d, event, code)
            d.sync()
            time.sleep(pause)
    finally:
        d.close()


def forceload_xz(x, z, top):
    """The column to force-load before a located stop's teleport: the probe's top when it found one, since
    the stop teleports to {tx} {tz}, else the /locate point."""
    return (top[0], top[2]) if top else (x, z)


def alive(srv, timeout=150):
    """True if the server console still answers a command (its main thread is not hung).
    Generous: a first teleport into the End stalled the server thread 70 s on 2026-12-13 and a
    60 s limit called that a hang."""
    mark = len(srv.lines)
    try:
        srv.send("list")
    except BrokenPipeError:
        return False
    return srv.wait_for(r"players online", timeout, mark) is not None


TOOLS = {
    "portablemc": "pip install portablemc",
    "Xvfb": "apt-get install xvfb",
    "convert": "apt-get install imagemagick",
    "java": "install Java 21",
}


def missing_tools(which=shutil.which):
    """One line per outside program the tour needs but can't find on PATH. Checked before the server
    starts: a fresh container without portablemc used to fail only at client launch, after every
    probe had run (40 minutes on 2026-12-20, and on 2026-12-14)."""
    return [f"{name} not found ({fix})" for name, fix in TOOLS.items() if not which(name)]


REFUSED_RE = re.compile(r"Client disconnected with reason: (.+)")


def refusal(lines):
    """Why the server turned this client away, or None. AE2 queues menus in a plain HashMap while its add-ons load in
    parallel; now and then an entry gets lost and the client sits on "Connection Lost" (2027-01-01)."""
    return next((m[1].strip() for line in lines if (m := REFUSED_RE.search(line))), None)


def needs_xlib(shots):
    """True when a stop sends input but python-xlib is not installed (checked up front, like missing_tools)."""
    sends = any(s.get("third_person") or any(c == "click" or hold_args(c) for c in s.get("commands", [])) for s in shots)
    return sends and not importlib.util.find_spec("Xlib")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack", nargs="?", default="bones-ascension")
    ap.add_argument("--out", default=None)
    ap.add_argument("--only", default=None, help="comma-separated shot names to take (default: all)")
    ap.add_argument("--part", default=None, metavar="N/M", help="take only the Nth of M even slices of the tour")
    ap.add_argument("--load-timeout", type=int, default=1500)
    ap.add_argument("--client-ram", type=int, default=None, help="client heap in GB (default: min(4, recommended_ram_gb))")
    ap.add_argument("--server-ram", type=int, default=4, help="server heap in GB")
    ap.add_argument("--batch", type=int, default=8, help="restart the client after this many stops (0: never)")
    ap.add_argument("--reprobe", action="store_true", help="probe again instead of using probe-cache.json")
    ap.add_argument("--keep", action="store_true", help="leave the server world in place for the next run")
    a = ap.parse_args()
    if missing := missing_tools():
        print("MISSING TOOLS\n  " + "\n  ".join(missing))
        return 1

    pack_dir = ROOT / "packs" / a.pack
    pack = json.loads((pack_dir / "pack.json").read_text())
    shots = json.loads((pack_dir / "shots.json").read_text())["shots"]
    if a.only:
        keep = set(a.only.split(","))
        shots = [s for s in shots if s["name"] in keep or s.get("always")]
    if a.part:
        try:
            shots = part_of(shots, a.part)
        except ValueError as e:
            ap.error(str(e))
    if needs_xlib(shots):
        print("MISSING TOOLS\n  a stop sends input, but python-xlib is not installed (pip install python-xlib)")
        return 1
    out = pathlib.Path(a.out or default_out(ROOT / "docs" / "screenshots", datetime.date.today(), a.part))
    out.mkdir(parents=True, exist_ok=True)
    server = (ROOT / "build" / f"{a.pack}-server").resolve()
    client = (ROOT / "build" / f"{a.pack}-client").resolve()
    pmc = (ROOT / "build" / "pmc").resolve()
    if not (server / "run.sh").exists():
        print(f"no server in {server}: run scripts/boot_test.py first")
        return 1
    lock = open(server / ".boot_test.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(f"BUSY: a boot test is running in {server}")
        return 1

    # client files
    want, errors = client_mods(pack_dir, client / "mods")
    if errors:
        print("DOWNLOAD FAIL\n  " + "\n  ".join(errors))
        return 1
    print(f"{len(want)} client mods")
    copy_overrides(pack_dir, client)
    # the server too: it kept the configs, scripts and datapack of the last boot test, so the tour showed an older pack (2027-01-01)
    copy_overrides(pack_dir, server)
    (client / "options.txt").write_text(OPTIONS)

    # server: fresh world, offline, our player opped and in spectator on join
    shutil.rmtree(server / "world", ignore_errors=True)
    props = server / "server.properties"
    kv = dict(l.split("=", 1) for l in props.read_text().splitlines() if "=" in l and not l.startswith("#"))
    # keep the watchdog: its crash report has the thread dump that explained the Immersive Petroleum freeze (2026-12-27)
    kv.update({"online-mode": "false", "view-distance": "5", "simulation-distance": "4", "spawn-protection": "0",
               "level-seed": str(pack.get("screenshot_seed", "bones-ascension")), "max-tick-time": "300000",
               "enforce-secure-profile": "false", "allow-flight": "true",  # a lagging test player looks like a flying one and was kicked (2027-01-01)
               "broadcast-console-to-ops": "false"})
    props.write_text("".join(f"{k}={v}\n" for k, v in kv.items()))
    # both JVMs share one box: each JVM uses ~3 GB on top of its heap (seen: 6 GB heap -> 7.6 GB RSS), so keep the heaps at 4 + 4 GB (3 GB ran out generating the End) on a 16 GB box so the kernel doesn't kill one
    (server / "user_jvm_args.txt").write_text(f"-Xms1G\n-Xmx{a.server_ram}G\n-XX:ReservedCodeCacheSize=160m\n")
    print("starting server...")
    t0 = time.time()
    srv = Proc(["bash", "run.sh", "nogui"], server, log=ROOT / "build" / "client_shots-server.log")
    if not srv.wait_for(r"\]: Done \(", a.load_timeout):
        print("server did not start:\n" + "".join(srv.lines[-40:]))
        srv.stop()
        return 1
    print(f"server up in {time.time() - t0:.0f} s")
    srv.send(f"op {PLAYER}")
    srv.send("gamerule doDaylightCycle false")
    srv.send("gamerule doWeatherCycle false")
    srv.send("gamerule doMobSpawning true")
    srv.send("gamerule fallDamage false")  # a "click" stop is in survival; a dead player can't play (2026-12-29)
    srv.send("gamerule doImmediateRespawn true")

    # /locate blocks the server thread, sometimes for over 30 s; with the client connected that trips
    # its keep-alive ("Timed out"). So find every structure now, before anyone joins.
    where, tops = {}, {}
    cache_file = pack_dir / "probe-cache.json"
    cache = load_cache(cache_file)
    for sh in shots:
        if loc := sh.get("locate"):
            dim, sid = loc.split("@") if "@" in loc else ("minecraft:overworld", loc)
            mark = len(srv.lines)
            kind = "biome" if sid.startswith("biome:") else "structure"
            sid = sid.removeprefix("biome:")
            srv.send(f"execute in {dim} run locate {kind} {sid}")
            m = srv.wait_for(r"nearest .+? is at \[(-?\d+), [~\d-]+, (-?\d+)\]|Could not find|[Nn]o structure", 600, mark)
            if m and m.group(1) is not None:
                where[sh["name"]] = (int(m.group(1)), int(m.group(2)))
                if r := sh.get("probe"):
                    px, pz = where[sh["name"]]
                    ox, oz = sh.get("probe_offset", (0, 0))
                    key = probe_key(kv["level-seed"], dim, sid, (px, pz), (ox, oz), r)
                    top = None if a.reprobe else cache.get(key)
                    if top:
                        pregenerate(srv, dim, px + ox, pz + oz, r)
                    if not top and (top := probe_top(srv, dim, px + ox, pz + oz, r)):
                        cache[key] = top
                        save_cache(cache_file, cache)
                    if top:
                        tops[sh["name"]] = top
                        print(f"  {sh['name']}: top at {top[0]} {top[1]} {top[2]}")
                    else:
                        print(f"  {sh['name']}: probe found nothing, stop skipped")
                        del where[sh["name"]]
            else:
                print(f"  {sh['name']}: {sid} not found, stop skipped")
    print(f"located {len(where)} structures in {time.time() - t0:.0f} s")

    # client in a virtual display
    disp = ":77"
    xvfb = subprocess.Popen(["Xvfb", disp, "-screen", "0", RES + "x24", "-nolisten", "tcp"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    env = dict(os.environ, DISPLAY=disp, LIBGL_ALWAYS_SOFTWARE="1", GALLIUM_DRIVER="llvmpipe",
               LP_NUM_THREADS=str(os.cpu_count() or 4))
    ram = a.client_ram or min(4, pack.get("recommended_ram_gb", 6))
    cmd = ["portablemc", "--main-dir", str(pmc), "start", "--mc-dir", str(client),
           f"neoforge::{pack['loader_version']}", "-u", PLAYER, "--resolution", RES,
           "--join-server", "127.0.0.1", f"--jvm-arg=-Xms1G,-Xmx{ram}G,-XX:ReservedCodeCacheSize=160m"]
    cli = None

    def launch():
        """Start a client process."""
        copy_overrides(pack_dir, client)  # Shoulder Surfing saves its last view there; a click needs first person
        return Proc(cmd, ROOT / "build", env=env, log=ROOT / "build" / "client_shots-client.log")

    def join(cli, mark):
        """Wait until cli has joined (server lines from mark on) and its first chunks are in; False if it never does."""
        t1, end = time.time(), time.time() + a.load_timeout
        while not srv.wait_for(rf"{PLAYER} joined the game", 10, mark):
            if cli.p.poll() is not None or srv.p.poll() is not None or time.time() > end:
                print("client never joined:\n" + "".join(cli.lines[-60:]))
                return False
            if why := refusal(list(cli.lines)):
                print(f"client refused by the server: {why}")
                return False
        print(f"client joined after {time.time() - t1:.0f} s")
        srv.send(f"gamemode spectator {PLAYER}")
        time.sleep(60)  # first chunks
        return True

    def restart(cli):
        """Replace the client with a fresh one that has joined, or None."""
        mark = len(srv.lines)
        gone = cli.p.poll() is not None
        cli.stop()
        if not gone:
            srv.wait_for(rf"{PLAYER} left the game", 60, mark)
        for _ in range(2):  # a refused client works after a fresh start
            mark = len(srv.lines)
            cli = launch()
            if join(cli, mark):
                return cli
            cli.stop()
            if srv.p.poll() is not None:
                break
        return None

    print("starting client...")
    try:
        cli = launch()
    except BaseException:
        # 2026-12-14: portablemc missing -> FileNotFoundError left the server running, holding the port
        srv.stop("stop", 90)
        xvfb.kill()
        raise
    index = [f"# {pack['name']} {pack['version']}: screenshot tour\n",
             f"Taken {datetime.date.today().isoformat()} by `scripts/client_shots.py` (software rendering, 1280x720, render distance 5).\n"]
    n, prev, stopped, unmet, third = 0, None, None, [], False
    try:
        # loading screen while mods initialise
        time.sleep(90)
        if cli.p.poll() is None:
            n += 1
            grab(disp, out / f"{n:02d}-loading.jpg")
            index.append(f"\n## {n:02d}. Loading\n![loading]({n:02d}-loading.jpg)\n\nNeoForge loading {len(want)} client mods.\n")
        if not join(cli, 0):
            if not refusal(list(cli.lines)) or not (again_cli := restart(cli)):
                return 1
            cli = again_cli
        todo, taken, retried = list(shots), 0, set()

        def gone(cli, mark):
            """True if the client exited or lost its connection since server line mark."""
            return cli.p.poll() is not None or any(f"{PLAYER} lost connection" in l for l in srv.lines[mark:])

        def again(cli, s):
            """Restart a client that died at stop s and put s back in front, once per stop; the new client or None.
            Usually the kernel's OOM killer: a fresh client has the memory back."""
            print(f"client disconnected or exited at {s['name']}; {'tour stopped' if s['name'] in retried else 'restarting it for another try'}")
            if s["name"] in retried:
                return None
            retried.add(s["name"])
            todo.insert(0, s)
            return restart(cli)

        while todo:
            s = todo.pop(0)
            if s.get("locate") and s["name"] not in where:
                continue
            if needs_restart(taken, a.batch):
                print(f"  {taken} stops done; restarting the client")
                cli, taken, third = restart(cli) or cli, 0, False
                if cli.p.poll() is not None:
                    stopped = s["name"]
                    break
            if third:  # with Shoulder Surfing, F5 goes behind, in front, over the shoulder, first person
                for _ in range(3):
                    press(disp, "F5")
                third = False
            taken += 1
            srv.send("tick unfreeze")  # a stop may end with "tick freeze" to hold its animals still
            srv.send(f"effect clear {PLAYER}")  # night vision from an End stop must not wash out the next one
            srv.send(f"gamemode spectator {PLAYER}")  # a stop may have switched to survival (siftite-return)
            mark, ok = len(srv.lines), True
            loc = s.get("locate")
            if loc:
                x, z = where[s["name"]]
            if loc:
                # load the target chunk before the teleport: a first entry into a dimension fires advancement
                # rewards whose loot modifiers (Aether gloves) read block entities at the player, and an unloaded
                # chunk there hangs the server thread until the watchdog kills it (2026-12-07)
                dim = loc.split("@")[0] if "@" in loc else "minecraft:overworld"
                fx, fz = forceload_xz(x, z, tops.get(s["name"]))
                srv.send(f"execute in {dim} run forceload add {fx} {fz}")
                time.sleep(20)
            for c in s.get("commands", []) if ok else []:
                if loc:
                    c = c.replace("{x}", str(x)).replace("{z}", str(z))
                    if s["name"] in tops:
                        tx, ty, tz = tops[s["name"]]
                        c = c.replace("{tx}", str(tx)).replace("{ty}", str(ty)).replace("{tz}", str(tz))
                if c.startswith("sleep "):
                    time.sleep(int(c.split()[1]))
                elif c == "click":
                    press(disp)
                    time.sleep(1)
                elif held := hold_args(c):
                    press(disp, *held)
                    time.sleep(1)
                else:
                    srv.send(for_player(c))
                    time.sleep(1)
            if not ok:
                continue
            missed = []  # counts only once the client has survived the stop: a retry gets a clean slate
            for cond in s.get("expect", []):
                met = passes(srv, for_player(cond))
                print(f"  {s['name']}: {'ok' if met else 'FAILED, never true'}: {cond}")
                missed += [] if met else [s["name"]]
            if s.get("third_person"):
                press(disp, "F5")
                third = True  # until every grab of this stop is done
            time.sleep(s.get("wait", 40))
            if loc:
                srv.send(f"execute in {dim} run forceload remove {fx} {fz}")
            # a hung server thread leaves the client on a stale frame, then on "Connection Lost"
            if not alive(srv):
                print(f"server stopped answering at {s['name']}; tour stopped")
                stopped = s["name"]
                break
            if gone(cli, mark):
                if fresh := again(cli, s):
                    cli, taken, third = fresh, 0, False
                    continue
                stopped = s["name"]
                break
            n += 1
            fn = f"{n:02d}-{s['name']}.jpg"
            grab(disp, out / fn)
            # structure stops: chunks may still be arriving, so wait until two grabs agree
            if s.get("settle", bool(loc)):
                diffs = settle(disp, out / fn)
                if len(diffs) > 1:
                    print(f"  {fn} was still drawing (diff {', '.join(f'{d:.3f}' for d in diffs if d is not None)}); kept the settled grab")
            # it can also die between the grabs (2026-12-24): the last one is then a black screen
            if gone(cli, mark):
                (out / fn).unlink()
                n -= 1
                if fresh := again(cli, s):
                    cli, taken, third = fresh, 0, False
                    continue
                stopped = s["name"]
                break
            unmet += missed
            # an undrawn world settles too: two empty-sky frames agree (jungle fortress, 2026-12-14)
            if s.get("settle", bool(loc)) and looks_blank(edges := edge_mean(out / fn)):
                print(f"  {fn} is blank (edges {edges:.4f}); waiting 45 s and retaking")
                time.sleep(45)
                grab(disp, out / fn)
                settle(disp, out / fn)  # the retake can catch chunks mid-stream, like any structure grab
                if looks_blank(edge_mean(out / fn)):
                    print(f"  {fn} still blank; dropped")
                    (out / fn).unlink()
                    n -= 1
                    continue
            # a long teleport can leave the old view on screen; retake once before saving a duplicate
            if same_screen(prev, out / fn):
                print(f"  {fn} matches the previous shot; waiting 30 s and retaking")
                time.sleep(30)
                grab(disp, out / fn)
                if same_screen(prev, out / fn):
                    print(f"  {fn} still matches the previous shot; dropped")
                    (out / fn).unlink()
                    n -= 1
                    continue
            prev = out / fn
            index.append(f"\n## {n:02d}. {s['title']}\n![{s['name']}]({fn})\n\n{s.get('caption', '')}\n")
            print(f"  shot {fn}")
    finally:
        (out / "index.md").write_text("".join(index))
        cli.stop()
        srv.stop("stop", 90)
        xvfb.kill()
        if not a.keep:
            shutil.rmtree(server / "world", ignore_errors=True)
    crash = sorted((client / "crash-reports").glob("*.txt")) if (client / "crash-reports").exists() else []
    print(f"{n} screenshots in {out}" + (f"; client crash report: {crash[-1]}" if crash else ""))
    # a tour that stopped early is a failure even with shots saved (2026-12-20: 3 of 53 shots, exit 0)
    return 0 if n > 1 and not stopped and not unmet else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Build a packwiz pack from packs/<name>/pack.json so Prism Launcher can sync it.

Usage: python3 scripts/export_packwiz.py [pack-name]   (default: bones-ascension)

For every mod it picks the newest build for the pack's Minecraft version and
loader, records the exact file and hash (this is the lockfile), and writes
packs/<name>/packwiz/{pack.toml,index.toml,mods/*.pw.toml}. Prism's pre-launch
packwiz-installer reads pack.toml and downloads whatever changed.

Sources:
  modrinth   - api.modrinth.com (slug)
  curseforge - api.cfwidget.com metadata (needs "cf_id" in pack.json); the jar
               is hashed from edge.forgecdn.net and packwiz-installer fetches it
               through the CurseForge API at install time.

It also fails if a Modrinth mod's required dependency is not in the pack, and
(scripts/modtoml.py) if any jar's own neoforge.mods.toml requires a mod id that
no jar provides or declares a pack mod incompatible. That check caches what it
read in packs/<name>/modids.json and only downloads new or bumped jars.

Pinning: "pin" in a pack.json mod entry locks it to one build instead of the
newest (Modrinth: version_number; CurseForge: file id). Use it when an update
breaks the boot test, and say why in "pin_reason".

--drift (opt-in, slow): for every Modrinth mod, look up the CurseForge project
with the same slug and warn when CurseForge has a build for this Minecraft
version and loader that is more than DRIFT_DAYS newer. Modrinth and CurseForge
copies can drift by months (ars-elemancy 1.17 vs 1.18.3 broke a boot); the fix
is to switch that mod to "source": "curseforge" with its cf_id.

Quarantine: a Modrinth or CurseForge build published less than QUARANTINE_HOURS ago is held
back and the newest older build is locked instead ("HELD" in the output), so a
same-day broken release never reaches players before a boot test has seen it.
A mod whose only builds are that fresh (a brand-new addition) still locks the
newest one, and a build already in the committed lock is kept (never
downgraded). "pin" skips the quarantine. --no-quarantine turns it off.

--diff: after locking, print every mod whose jar differs from the lock
committed at git HEAD (BUMP old -> new, NEW, GONE). Use it to list the
upstream updates a run picked up in the day's notes.

Overrides: it first runs build_quests.py (quests/*.json -> overrides/config/
ftbquests/), then mirrors packs/<name>/overrides/ into packwiz/ so configs and
the questbook ship as ordinary index entries. packwiz-installer writes them
into the instance folder (.minecraft) on every launch.
"""
import hashlib, json, pathlib, re, shutil, subprocess, sys, urllib.error, urllib.parse, urllib.request

import build_quests
import modtoml

UA = {"User-Agent": "PapiiBones/modpacks export_packwiz"}
ROOT = pathlib.Path(__file__).resolve().parent.parent


def get(url, raw=False, tries=4):
    """GET with retries: CI runners see connection resets and short reads from forgecdn/cfwidget."""
    import http.client, time
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                data = r.read()
            return data if raw else json.loads(data)
        except urllib.error.HTTPError as e:
            if e.code < 500 or n == tries - 1:
                raise
        except (urllib.error.URLError, http.client.IncompleteRead, ConnectionError, TimeoutError):
            if n == tries - 1:
                raise
        time.sleep(2 ** n)


def q(v):
    return urllib.parse.quote(json.dumps(v))


def toml_str(s):
    return json.dumps(s)  # JSON string escaping is valid TOML basic-string escaping


def latest_neoforge(mc):
    xml = get("https://maven.neoforged.net/releases/net/neoforged/neoforge/maven-metadata.xml", raw=True).decode()
    prefix = mc.split(".", 1)[1] + "."  # 1.21.1 -> 21.1.
    vs = [v for v in re.findall(r"<version>([^<]+)</version>", xml) if v.startswith(prefix) and "beta" not in v]
    return max(vs, key=lambda v: [int(x) for x in v.split(".")])


# pack.json "loader_version" pins the loader; without it the newest stable build is used.


QUARANTINE_HOURS = 48
QUARANTINE = "--no-quarantine" not in sys.argv


def _when(v):
    """Publish time of a Modrinth version or a cfwidget file, as an aware datetime."""
    import datetime
    t = v.get("date_published") or v["uploaded_at"]
    return datetime.datetime.fromisoformat(t.replace("Z", "+00:00"))


def pick(versions, quarantine=False, now=None):
    """Newest release (else newest build) among Modrinth versions or cfwidget files.
    With quarantine, builds younger than QUARANTINE_HOURS are skipped when an older
    one exists; returns (version, held)."""
    import datetime
    rel = [v for v in versions if v.get("version_type", v.get("type")) == "release"] or versions
    best = max(rel, key=_when)
    if not quarantine:
        return best, None
    now = now or datetime.datetime.now(datetime.timezone.utc)
    cutoff = now - datetime.timedelta(hours=QUARANTINE_HOURS)
    old = [v for v in rel if _when(v) < cutoff]
    if not old or best in old:
        return best, None
    return max(old, key=_when), best


def modrinth(mod, mc, loader, committed=None):
    vs = get(f"https://api.modrinth.com/v2/project/{mod['slug']}/version"
             f"?loaders={q([loader])}&game_versions={q([mc])}")
    if not vs:
        raise LookupError(f"no {loader} {mc} build on Modrinth")
    if pin := mod.get("pin"):
        vs = [v for v in vs if v["version_number"] == str(pin)]
        if not vs:
            raise LookupError(f"pinned version {pin} not found on Modrinth")
    v, held = pick(vs, quarantine=QUARANTINE and not mod.get("pin"))
    if held and committed in {f["filename"] for f in held["files"]}:
        v, held = held, None  # already shipped in the committed lock: quarantine never downgrades
    f = next((f for f in v["files"] if f["primary"]), v["files"][0])
    meta = {
        "filename": f["filename"],
        "url": f["url"],
        "hash-format": "sha512",
        "hash": f["hashes"]["sha512"],
        "update": f'[update.modrinth]\nmod-id = {toml_str(v["project_id"])}\nversion = {toml_str(v["id"])}\n',
        "version": v["version_number"],
        "date": v["date_published"][:10],
    }
    if held:
        meta["held"] = f'{held["version_number"]} ({held["date_published"][:16].replace("T", " ")} UTC)'
    deps = [d["project_id"] for d in v["dependencies"] if d["dependency_type"] == "required" and d.get("project_id")]
    return meta, v["project_id"], deps


def read_lock(path):
    """Previous CurseForge lock from an existing .pw.toml, or None."""
    if not path.exists():
        return None
    t = path.read_text()
    m = {k: re.search(rf'^{k} = "?([^"\n]+)"?$', t, re.M) for k in ("filename", "hash", "file-id", "project-id")}
    if not all(m.values()):
        return None
    lock = {k: v.group(1) for k, v in m.items()}
    if name := re.search(r'^name = "((?:[^"\\]|\\.)*)"$', t, re.M):
        lock["name"] = json.loads(f'"{name.group(1)}"')
    return lock


def committed_filenames(mods_dir):
    """{slug: jar filename} for the .pw.toml files committed at git HEAD ({} outside git)."""
    rel = mods_dir.relative_to(ROOT).as_posix()
    try:
        names = subprocess.run(["git", "-C", str(ROOT), "ls-tree", "--name-only", "HEAD", rel + "/"],
                               capture_output=True, text=True, check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        return {}
    out = {}
    for n in names:
        if n.endswith(".pw.toml"):
            t = subprocess.run(["git", "-C", str(ROOT), "show", f"HEAD:{n}"], capture_output=True, text=True).stdout
            if m := re.search(r'^filename = "([^"]+)"', t, re.M):
                out[n.rsplit("/", 1)[1][: -len(".pw.toml")]] = m.group(1)
    return out


def curseforge(mod, mc, loader, prev=None):
    if "cf_id" not in mod:
        raise LookupError("curseforge mod needs cf_id in pack.json")
    try:
        d = get(f"https://api.cfwidget.com/{mod['cf_id']}")
    except urllib.error.HTTPError as e:
        # cfwidget can 522 on single project ids for hours (2026-12-19). With a committed lock for
        # the same project, keep it rather than fail the whole export; with none, there is nothing to keep.
        if e.code < 500 or not prev or prev["project-id"] != str(mod["cf_id"]):
            raise
        if mod.get("pin") and int(mod["pin"]) != int(prev["file-id"]):
            raise  # a new pin can't be honoured without cfwidget
        print(f"WARN {mod['slug']}: cfwidget HTTP {e.code}; kept the committed lock {prev['filename']}")
        return {
            "filename": prev["filename"],
            "url": None,
            "hash-format": "sha1",
            "hash": prev["hash"],
            "update": f"[update.curseforge]\nfile-id = {int(prev['file-id'])}\nproject-id = {mod['cf_id']}\n",
            "version": prev["filename"] + f" (kept: cfwidget unreachable, HTTP {e.code})",
            "title": prev.get("name"),
        }, None, []
    lname = {"neoforge": "NeoForge", "forge": "Forge", "fabric": "Fabric", "quilt": "Quilt"}[loader]
    fs = [f for f in d["files"] if mc in f["versions"] and lname in f["versions"]]
    if not fs:
        raise LookupError(f"no {lname} {mc} build on CurseForge")
    if pin := mod.get("pin"):
        fs = [f for f in fs if f["id"] == int(pin)]
        if not fs:
            raise LookupError(f"pinned file id {pin} not found on CurseForge")
        prev = prev if prev and int(prev["file-id"]) == int(pin) else None
    f, held = pick(fs, quarantine=QUARANTINE and not mod.get("pin"))
    if held and prev and int(prev["file-id"]) == held["id"]:
        f, held = held, None  # already shipped in the committed lock: quarantine never downgrades
    fid = f["id"]
    # cfwidget serves its file list from several caches that can lag behind each
    # other, so "newest" flips between runs. CurseForge file ids only grow: keep
    # a committed lock that is newer than what this run sees (never downgrade).
    if prev and prev["project-id"] == str(mod["cf_id"]) and int(prev["file-id"]) > fid:
        pfid = int(prev["file-id"])
        return {
            "filename": prev["filename"],
            "url": None,
            "hash-format": "sha1",
            "hash": prev["hash"],
            "update": f"[update.curseforge]\nfile-id = {pfid}\nproject-id = {mod['cf_id']}\n",
            "version": prev["filename"] + " (kept: newer than cfwidget's list)",
            "title": d.get("title"),
        }, None, []
    if prev and prev["project-id"] == str(mod["cf_id"]) and int(prev["file-id"]) == fid:
        h = prev["hash"]  # same file as the committed lock: no need to download it again
    else:
        h = hashlib.sha1(get(f"https://edge.forgecdn.net/files/{fid // 1000}/{fid % 1000}/{urllib.parse.quote(f['name'])}", raw=True)).hexdigest()
    meta = {
        "filename": f["name"],
        "url": None,
        "hash-format": "sha1",
        "hash": h,
        "update": f"[update.curseforge]\nfile-id = {fid}\nproject-id = {mod['cf_id']}\n",
        "version": f["display"],
        "title": d.get("title"),
    }
    if held:
        meta["held"] = f'{held["display"]} ({held["uploaded_at"][:16].replace("T", " ")} UTC)'
    return meta, None, []


DRIFT_DAYS = 30


def drift(mod, meta, mc, loader):
    """Warning text if CurseForge has a much newer build than the Modrinth lock, else None."""
    import datetime
    try:
        d = get(f"https://api.cfwidget.com/minecraft/mc-mods/{mod['slug']}")
    except Exception:
        return None  # no CurseForge project under that slug
    lname = {"neoforge": "NeoForge", "forge": "Forge", "fabric": "Fabric", "quilt": "Quilt"}[loader]
    fs = [f for f in d.get("files", []) if mc in f["versions"] and lname in f["versions"] and f["type"] == "release"]
    if not fs:
        return None
    f = max(fs, key=lambda f: f["uploaded_at"])
    cf, mr = datetime.date.fromisoformat(f["uploaded_at"][:10]), datetime.date.fromisoformat(meta["date"])
    if (cf - mr).days > DRIFT_DAYS:
        return (f"{mod['slug']}: CurseForge has {f['display']} ({cf}), Modrinth lock is {meta['version']} ({mr}); "
                f"consider \"source\": \"curseforge\", \"cf_id\": {d.get('id')}")
    return None


def pw_toml(mod, meta):
    """The .pw.toml text for one locked mod. A mod with "optional": true gets an [option]
    block (off unless "default": true), which packwiz-installer shows as a checkbox."""
    body = f'name = {toml_str(meta.get("title") or mod["slug"])}\nfilename = {toml_str(meta["filename"])}\nside = {toml_str(mod["side"])}\n\n[download]\n'
    if meta["url"]:
        body += f'url = {toml_str(meta["url"])}\n'
    else:
        body += 'mode = "metadata:curseforge"\n'
    body += f'hash-format = "{meta["hash-format"]}"\nhash = "{meta["hash"]}"\n'
    if mod.get("optional"):
        body += f'\n[option]\noptional = true\ndefault = {"true" if mod.get("default") else "false"}\n'
        if mod.get("description"):
            body += f'description = {toml_str(mod["description"])}\n'
    return body + f'\n{meta["update"]}'


def stage_dir(out):
    """A fresh copy of out/ beside it to write into, so a crash mid-export leaves out/ as it was.
    (A reader that holds file paths across the swap can still mix old and new files: don't export
    while boot_test.py or client_shots.py runs.)"""
    stage = out.with_name(f".{out.name}.staging")
    if stage.exists():  # left behind by a crashed run
        shutil.rmtree(stage)
    old = out.with_name(f".{out.name}.old")
    if not out.exists() and old.is_dir():  # killed between swap_in's two renames
        old.rename(out)
    if out.is_dir():
        shutil.copytree(out, stage)
    else:
        stage.mkdir(parents=True)
    return stage


def swap_in(stage, out):
    """Replace out/ with stage/: two renames, so out/ is missing only for an instant."""
    old = out.with_name(f".{out.name}.old")
    if old.exists():
        shutil.rmtree(old)
    if out.exists():
        out.rename(old)
    stage.rename(out)
    if old.exists():
        shutil.rmtree(old)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check_drift = "--drift" in sys.argv
    name = args[0] if args else "bones-ascension"
    pack_dir = ROOT / "packs" / name
    pack = json.loads((pack_dir / "pack.json").read_text())
    mc, loader = pack["minecraft"], pack["loader"]
    live = pack_dir / "packwiz"
    out = stage_dir(live)  # written here, swapped in at the end
    mods_dir = out / "mods"
    mods_dir.mkdir(parents=True, exist_ok=True)
    # overrides: rebuild quests, then mirror overrides/ (everything but mods/ and the toml roots)
    quest_errors = build_quests.build(name)
    for p in out.iterdir():
        if p.is_dir() and p.name != "mods":
            shutil.rmtree(p)
    overrides = pack_dir / "overrides"
    if overrides.is_dir():
        for p in sorted(overrides.rglob("*")):
            if p.is_file():
                dest = out / p.relative_to(overrides)
                if dest.relative_to(out).parts[0] == "mods" or dest.parent == out:
                    quest_errors.append(f"override {p.relative_to(pack_dir)}: only subfolders other than mods/ are allowed")
                    continue
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(p.read_bytes())

    prev_locks = {p.name[: -len(".pw.toml")]: read_lock(p) for p in mods_dir.glob("*.pw.toml")}
    for old in mods_dir.glob("*.pw.toml"):
        old.unlink()

    committed = committed_filenames(live / "mods")
    errors, lock, ids, wanted = list(quest_errors), {}, {}, {}
    lookup_failed = []
    for mod in pack["mods"]:
        slug, src = mod["slug"], mod.get("source", "modrinth")
        try:
            if src == "curseforge":
                meta, pid, deps = curseforge(mod, mc, loader, prev_locks.get(slug))
            else:
                meta, pid, deps = modrinth(mod, mc, loader, committed.get(slug))
        except Exception as e:  # report every bad mod, not just the first
            errors.append(f"{slug}: {e}")
            lookup_failed.append(slug)
            continue
        if pid:
            ids[pid] = slug
            wanted[slug] = deps
        lock[slug] = meta
        (mods_dir / f"{slug}.pw.toml").write_text(pw_toml(mod, meta))
        if meta.get("held"):
            print(f"HELD {slug:45} {meta['version']}  (newer {meta['held']} is under {QUARANTINE_HOURS}h old)")
        else:
            print(f"ok   {slug:45} {meta['version']}")

    missing = sorted({(slug, dep) for slug, deps in wanted.items() for dep in deps if dep not in ids})
    if missing:
        names = {p["id"]: p["slug"] for p in get(f"https://api.modrinth.com/v2/projects?ids={q(sorted({d for _, d in missing}))}")}
        for slug, dep in missing:
            if dep in names:
                errors.append(f"{slug}: required dependency {names[dep]} is not in pack.json")
            else:  # the dependency's Modrinth project was deleted; nothing to add
                print(f"WARN {slug}: required dependency {dep} no longer exists on Modrinth")

    if lookup_failed:  # modtoml.check prunes modids.json to this run's lock, which lacks the failed mods
        print(f"mods.toml check skipped: {len(lookup_failed)} lookup(s) failed")
    elif "--no-modtoml" not in sys.argv:
        errors += modtoml.check(pack_dir, pack, lock, get)

    neo = (pack.get("loader_version") or latest_neoforge(mc)) if loader == "neoforge" else None
    files = sorted(p for p in out.rglob("*") if p.is_file() and p.name not in ("pack.toml", "index.toml"))
    index = 'hash-format = "sha256"\n'
    for p in files:
        rel = p.relative_to(out).as_posix()
        meta = "\nmetafile = true" if rel.startswith("mods/") and rel.endswith(".pw.toml") else ""
        index += f'\n[[files]]\nfile = {toml_str(rel)}\nhash = "{hashlib.sha256(p.read_bytes()).hexdigest()}"{meta}\n'
    (out / "index.toml").write_text(index)
    versions = f'minecraft = "{mc}"\n' + (f'neoforge = "{neo}"\n' if neo else "")
    (out / "pack.toml").write_text(
        f'name = {toml_str(pack["name"])}\nauthor = "PapiiBones"\nversion = {toml_str(pack["version"])}\n'
        f'pack-format = "packwiz:1.1.0"\n\n[index]\nfile = "index.toml"\nhash-format = "sha256"\n'
        f'hash = "{hashlib.sha256((out / "index.toml").read_bytes()).hexdigest()}"\n\n[versions]\n{versions}')

    if check_drift:
        for mod in pack["mods"]:
            if mod.get("source", "modrinth") == "modrinth" and mod["slug"] in lock:
                if w := drift(mod, lock[mod["slug"]], mc, loader):
                    print(f"DRIFT {w}")

    if "--diff" in sys.argv:
        old = committed_filenames(live / "mods")
        for slug in sorted(set(old) | set(lock)):
            new = lock.get(slug, {}).get("filename")
            if slug not in lock:
                print(f"GONE {slug:45} {old[slug]}")
            elif slug not in old:
                print(f"NEW  {slug:45} {new}")
            elif old[slug] != new:
                print(f"BUMP {slug:45} {old[slug]} -> {new}")

    if lookup_failed:  # swapping in would drop those mods' locks (2026-12-19: cfwidget 522s): keep packwiz/ as it was
        shutil.rmtree(out)
        print(f"\n{len(lock)} of {len(pack['mods'])} mods resolved; packwiz/ left unchanged")
    else:
        swap_in(out, live)
        print(f"\n{len(lock)} mods locked, minecraft {mc}" + (f", neoforge {neo}" if neo else ""))
    for e in errors:
        print(f"FAIL {e}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()

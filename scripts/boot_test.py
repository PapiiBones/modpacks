#!/usr/bin/env python3
"""Boot the pack as a headless NeoForge dedicated server and report the result.

Usage: python3 scripts/boot_test.py [pack-name] [--dir WORKDIR] [--timeout SECONDS]

Reads the committed packs/<name>/packwiz/ files (so it tests exactly what
Prism ships), installs the pinned NeoForge server, downloads every mod whose
side is "server" or "both" (hash-checked), accepts the EULA, starts the server
with a small pre-generated world and waits for "Done (". It then sends "stop".

Exit code 0 = server reached "Done"; 1 = crash, timeout or download error.
The last log lines, any crash report, and mod-loading errors are printed.
Needs Java 21 on PATH.
"""
import argparse, hashlib, json, pathlib, re, subprocess, sys, time, tomllib, urllib.parse, urllib.request, zipfile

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


def missing_quest_items(pack_dir, mods):
    """Modded item ids used in quests/*.json that no server-side jar defines (lang key or item model)."""
    ids = set()
    for f in (pack_dir / "quests").glob("*.json"):
        ids |= set(re.findall(r'"(?:item|icon)": "([a-z0-9_.-]+:[a-z0-9_/.-]+)"', f.read_text()))
    ids = {i for i in ids if not i.startswith("minecraft:")}
    if not ids:
        return []
    known = set()
    for jar in mods.glob("*.jar"):
        with zipfile.ZipFile(jar) as z:
            for n in z.namelist():
                if m := re.fullmatch(r"assets/([^/]+)/models/item/([^/]+)\.json", n):
                    known.add(f"{m[1]}:{m[2]}")
                elif re.fullmatch(r"assets/[^/]+/lang/en_us\.json", n):
                    try:
                        for k in json.loads(z.read(n)):
                            if m := re.fullmatch(r"(?:item|block)\.([^.]+)\.([^.]+)", k):
                                known.add(f"{m[1]}:{m[2]}")
                    except ValueError:
                        pass
    return sorted(ids - known)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack", nargs="?", default="bones-ascension")
    ap.add_argument("--dir", default=None)
    ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args()

    pack_dir = ROOT / "packs" / a.pack
    pack = json.loads((pack_dir / "pack.json").read_text())
    work = pathlib.Path(a.dir or ROOT / "build" / f"{a.pack}-server").resolve()
    mods = work / "mods"
    mods.mkdir(parents=True, exist_ok=True)

    # 1. NeoForge server
    nf = pack["loader_version"]
    if not (work / "run.sh").exists():
        inst = work / "installer.jar"
        inst.write_bytes(fetch(f"https://maven.neoforged.net/releases/net/neoforged/neoforge/{nf}/neoforge-{nf}-installer.jar"))
        subprocess.run(["java", "-jar", str(inst), "--install-server", str(work)], check=True,
                       stdout=subprocess.DEVNULL)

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
    if bad := missing_quest_items(pack_dir, mods):
        print("QUEST ITEM FAIL (not defined by any server-side mod):\n  " + "\n  ".join(bad))
        return 1

    # 2b. overrides (config/, questbook): copy every non-mod index entry, as packwiz-installer would
    pw = pack_dir / "packwiz"
    idx = tomllib.loads((pw / "index.toml").read_text())
    n_over = 0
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
    (work / "user_jvm_args.txt").write_text(f"-Xms2G\n-Xmx{max(4, pack.get('recommended_ram_gb', 6) - 2)}G\n")
    for crash in (work / "crash-reports").glob("*.txt") if (work / "crash-reports").exists() else []:
        crash.unlink()

    start = time.time()
    proc = subprocess.Popen(["bash", "run.sh", "nogui"], cwd=work, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    tail, done, notable = [], False, []
    pat = re.compile(r"(ERROR|FATAL|Exception|Missing or unsupported mandatory dependencies|Mod loading error)")
    quest_lines = []
    for line in proc.stdout:
        tail = (tail + [line.rstrip()])[-60:]
        if "Loaded" in line and "chapter groups" in line:
            quest_lines.append(line.rstrip())
        elif re.search(r"failed to (load|read)|Unknown item|can't read lang", line, re.I) and len(quest_lines) < 40:
            quest_lines.append(line.rstrip())
        if pat.search(line) and len(notable) < 80:
            notable.append(line.rstrip())
        if re.search(r"Done \(\d", line):
            done = True
            secs = time.time() - start
            proc.stdin.write("stop\n")
            proc.stdin.flush()
        if time.time() - start > a.timeout:
            proc.kill()
            break
    proc.wait()

    if done:
        print(f"BOOT OK  {a.pack} {pack['version']}: dedicated server reached Done in {secs:.0f}s")
        for l in quest_lines:
            print(f"  quests: {l}")
        if notable:
            print(f"  ({len(notable)} ERROR/Exception lines logged; see {work}/logs/latest.log)")
        return 0
    print(f"BOOT FAIL  {a.pack} {pack['version']} (exit {proc.returncode})")
    print("--- notable lines ---\n" + "\n".join(notable[:40]))
    print("--- last lines ---\n" + "\n".join(tail))
    for crash in sorted((work / "crash-reports").glob("*.txt")) if (work / "crash-reports").exists() else []:
        print(f"--- {crash.name} ---\n" + "\n".join(crash.read_text().splitlines()[:60]))
    return 1


if __name__ == "__main__":
    sys.exit(main())

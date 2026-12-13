#!/usr/bin/env python3
"""List the item, entity and advancement ids the pack's server-side jars define.

Usage: python3 scripts/ids.py [pack-name] [--dir WORKDIR] [--kind item|entity|advancement]
                              [--ns NAMESPACE] [--grep REGEX]

Reads the jar cache that scripts/boot_test.py fills (build/<pack>-server/mods),
so run the boot test once first. Ids are found the same way the boot test's
quest check finds them (item models, item. lang keys, advancement JSON), so an id
listed here passes that check. Use it while writing quests/*.json and KubeJS
gates, e.g.:

  python3 scripts/ids.py --ns mekanism --grep 'enrich|infuser'
  python3 scripts/ids.py --kind entity --ns twilightforest
  python3 scripts/ids.py --recipes ae2 --grep inscriber     # recipe ids for gates
"""
import argparse, io, json, pathlib, re, sys, zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent


def scan(mods):
    """Ids defined by every jar in mods/, including jar-in-jar mods (META-INF/jarjar/*.jar),
    so bundles such as Create Aeronautics (which ships Simulated and Offroad inside) count."""
    known = {"item": set(), "entity": set(), "advancement": set(), "recipe": set()}
    for jar in sorted(mods.glob("*.jar")):
        with zipfile.ZipFile(jar) as z:
            scan_zip(z, known)
    return known


def scan_zip(z, known, depth=0):
    for n in z.namelist():
        if m := re.fullmatch(r"assets/([^/]+)/models/item/([^/]+)\.json", n):
            known["item"].add(f"{m[1]}:{m[2]}")
        elif m := re.fullmatch(r"data/([^/]+)/advancements?/(.+)\.json", n):
            known["advancement"].add(f"{m[1]}:{m[2]}")
        elif m := re.fullmatch(r"data/([^/]+)/recipes?/(.+)\.json", n):
            known["recipe"].add(f"{m[1]}:{m[2]}")
        elif re.fullmatch(r"assets/[^/]+/lang/en_us\.json", n):
            try:
                for k in json.loads(z.read(n)):
                    # item. keys only: a block. key names the block, and its item can have
                    # another id (hephaestus_forge -> hephaestus_forge_tier_1).
                    if m := re.fullmatch(r"item\.([^.]+)\.([^.]+)", k):
                        known["item"].add(f"{m[1]}:{m[2]}")
                    elif m := re.fullmatch(r"entity\.([^.]+)\.([^.]+)", k):
                        known["entity"].add(f"{m[1]}:{m[2]}")
            except ValueError:
                pass
        elif depth < 2 and re.fullmatch(r"META-INF/jarjar/[^/]+\.jar", n):
            with zipfile.ZipFile(io.BytesIO(z.read(n))) as inner:
                scan_zip(inner, known, depth + 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack", nargs="?", default="bones-ascension")
    ap.add_argument("--dir", default=None)
    ap.add_argument("--kind", choices=["item", "entity", "advancement", "recipe"], default="item")
    ap.add_argument("--recipes", metavar="NS", help="shortcut for --kind recipe --ns NS")
    ap.add_argument("--ns", help="only this namespace")
    ap.add_argument("--grep", help="only ids matching this regex")
    a = ap.parse_args()
    if a.recipes:
        a.kind, a.ns = "recipe", a.recipes

    mods = pathlib.Path(a.dir or ROOT / "build" / f"{a.pack}-server").resolve() / "mods"
    if not any(mods.glob("*.jar")):
        sys.exit(f"no jars in {mods}; run scripts/boot_test.py first")
    ids = sorted(scan(mods)[a.kind])
    if a.ns:
        ids = [i for i in ids if i.split(":", 1)[0] == a.ns]
    if a.grep:
        ids = [i for i in ids if re.search(a.grep, i)]
    print("\n".join(ids))
    print(f"{len(ids)} {a.kind} ids", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:  # piped into head
        pass

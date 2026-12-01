#!/usr/bin/env python3
"""Check candidate Modrinth mods before adding them to a pack.

Usage: python3 scripts/candidates.py [--pack bones-ascension] SLUG [SLUG ...]

For each slug it prints whether a build exists for the pack's Minecraft version
and loader, the newest version, its date and release type, the project's
downloads, and every required dependency that is not in pack.json yet. Use it
before editing pack.json; export_packwiz.py still does the real lock and checks.
"""
import argparse, json, pathlib, sys, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = "https://api.modrinth.com/v2"
UA = {"User-Agent": "PapiiBones/modpacks candidates"}


def get(path):
    with urllib.request.urlopen(urllib.request.Request(API + path, headers=UA), timeout=60) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", default="bones-ascension")
    ap.add_argument("slugs", nargs="+")
    a = ap.parse_args()
    pack = json.loads((ROOT / "packs" / a.pack / "pack.json").read_text())
    have = {m.get("slug") for m in pack["mods"]}
    q = urllib.parse.urlencode({"loaders": json.dumps([pack["loader"]]),
                                "game_versions": json.dumps([pack["minecraft"]])})
    names = {}
    for slug in a.slugs:
        try:
            proj = get(f"/project/{slug}")
        except Exception:
            print(f"{slug:32} not on Modrinth")
            continue
        vers = get(f"/project/{slug}/version?{q}")
        tag = " (already in pack)" if slug in have else ""
        if not vers:
            print(f"{slug:32} 0 builds for {pack['loader']} {pack['minecraft']}{tag}")
            continue
        v = vers[0]
        missing = []
        for dep in v["dependencies"]:
            if dep["dependency_type"] != "required" or not dep.get("project_id"):
                continue
            pid = dep["project_id"]
            if pid not in names:
                names[pid] = get(f"/project/{pid}")["slug"]
            if names[pid] not in have:
                missing.append(names[pid])
        print(f"{slug:32} {len(vers):3} builds  {v['version_number']}  {v['date_published'][:10]}  "
              f"{v['version_type']:7} {proj['downloads']:>10,} dl  needs: {', '.join(missing) or '-'}{tag}")


if __name__ == "__main__":
    sys.exit(main())

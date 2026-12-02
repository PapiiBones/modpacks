#!/usr/bin/env python3
"""Check candidate Modrinth mods before adding them to a pack.

Usage: python3 scripts/candidates.py [--pack bones-ascension] [--cf] SLUG [SLUG ...]

For each slug it prints whether a build exists for the pack's Minecraft version
and loader, the newest version, its date and release type, the project's
downloads, and every required dependency that is not in pack.json yet. Use it
before editing pack.json; export_packwiz.py still does the real lock and checks.

With --cf the slugs are CurseForge slugs (the last part of the project URL). It
prints the cf_id to paste into pack.json and the newest build for the pack's
Minecraft version and loader. cfwidget has no dependency data, so check the
mod page for required dependencies; export_packwiz.py's mods.toml check catches
any that are missed.
"""
import argparse, json, pathlib, sys, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = "https://api.modrinth.com/v2"
UA = {"User-Agent": "PapiiBones/modpacks candidates"}
CFW = "https://api.cfwidget.com/minecraft/mc-mods/"
CF_LOADERS = {"neoforge": "NeoForge", "forge": "Forge", "fabric": "Fabric", "quilt": "Quilt"}


def get(path):
    with urllib.request.urlopen(urllib.request.Request(API + path, headers=UA), timeout=60) as r:
        return json.load(r)


def curseforge(slugs, pack):
    have = {m.get("cf_id") for m in pack["mods"]}
    loader = CF_LOADERS.get(pack["loader"], pack["loader"])
    for slug in slugs:
        try:
            with urllib.request.urlopen(urllib.request.Request(CFW + slug, headers=UA), timeout=60) as r:
                d = json.load(r)
        except Exception:
            print(f"{slug:32} not on CurseForge (or cfwidget has not indexed it yet; retry later)")
            continue
        tag = " (already in pack)" if d["id"] in have else ""
        fs = sorted((f for f in d.get("files", [])
                     if pack["minecraft"] in f["versions"] and loader in f["versions"]),
                    key=lambda f: f["uploaded_at"], reverse=True)
        if not fs:
            print(f"{slug:32} cf_id {d['id']:<8} 0 builds for {pack['loader']} {pack['minecraft']}{tag}")
            continue
        f = fs[0]
        print(f"{slug:32} cf_id {d['id']:<8} {len(fs):3} builds  {f['name']}  {f['uploaded_at'][:10]}  "
              f"{f['type']:7} {d['downloads']['total']:>12,} dl{tag}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", default="bones-ascension")
    ap.add_argument("--cf", action="store_true", help="look the slugs up on CurseForge instead of Modrinth")
    ap.add_argument("slugs", nargs="+")
    a = ap.parse_args()
    pack = json.loads((ROOT / "packs" / a.pack / "pack.json").read_text())
    if a.cf:
        return curseforge(a.slugs, pack)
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

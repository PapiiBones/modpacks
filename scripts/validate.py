#!/usr/bin/env python3
"""Validate every packs/*/pack.json. Usage: python3 scripts/validate.py"""
import json, pathlib, sys

REQUIRED = {"name", "version", "minecraft", "loader", "mods"}
LOADERS = {"fabric", "forge", "neoforge", "quilt"}
SIDES = {"client", "server", "both"}
SOURCES = {"modrinth", "curseforge"}

def check(path):
    errs = []
    pack = json.loads(path.read_text())
    for k in sorted(REQUIRED - pack.keys()):
        errs.append(f"missing key: {k}")
    if pack.get("loader") not in LOADERS:
        errs.append(f"bad loader: {pack.get('loader')}")
    seen = set()
    for m in pack.get("mods", []):
        slug = m.get("slug")
        if not slug:
            errs.append("mod without slug")
        elif slug in seen:
            errs.append(f"duplicate mod: {slug}")
        seen.add(slug)
        if m.get("source", "modrinth") not in SOURCES:
            errs.append(f"{slug}: bad source")
        if m.get("side") not in SIDES:
            errs.append(f"{slug}: bad side {m.get('side')}")
        if "chapters" in pack and m.get("chapter") not in pack["chapters"]:
            errs.append(f"{slug}: chapter {m.get('chapter')!r} not in pack chapters")
        if "categories" in pack and m.get("category") not in pack["categories"]:
            errs.append(f"{slug}: category {m.get('category')!r} not in pack categories")
        if not m.get("why"):
            errs.append(f"{slug}: missing why")
    return pack, errs

bad = 0
for p in sorted(pathlib.Path("packs").glob("*/pack.json")):
    pack, errs = check(p)
    status = "FAIL" if errs else "ok"
    print(f"{status}  {p.parent.name}  ({pack.get('minecraft')}, {pack.get('loader')}, {len(pack.get('mods', []))} mods)")
    for e in errs:
        print(f"      - {e}")
    bad += bool(errs)
sys.exit(1 if bad else 0)

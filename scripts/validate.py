#!/usr/bin/env python3
"""Validate every packs/*/pack.json. Usage: python3 scripts/validate.py"""
import math, re, json, pathlib, sys

REQUIRED = {"name", "version", "minecraft", "loader", "mods"}
LOADERS = {"fabric", "forge", "neoforge", "quilt"}
SIDES = {"client", "server", "both"}
SOURCES = {"modrinth", "curseforge"}

def option_errors(m):
    """pw_toml writes an [option] block only for "optional": true, so default/description alone would be dropped."""
    if ("default" in m or "description" in m) and not m.get("optional"):
        return [f'{m.get("slug")}: default/description need "optional": true']
    return []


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
        errs += option_errors(m)
    return pack, errs

def check_layout(pack_dir):
    """Two quests at the same x/y in one chapter are drawn on top of each other, so one can't be clicked."""
    errs = []
    for qf in sorted((pack_dir / "quests").glob("*.json")):
        seen = {}
        for q in json.loads(qf.read_text()).get("quests", []):
            pos = (q.get("x"), q.get("y"))
            if pos in seen:
                errs.append(f"{qf.name}: quests {seen[pos]!r} and {q.get('key')!r} share position {pos}")
            seen.setdefault(pos, q.get("key"))
    return errs

def check_locate(pack_dir):
    """locate.json: every dimension, structure and biome namespace must be a mod id some jar provides (modids.json)."""
    loc, cache = pack_dir / "locate.json", pack_dir / "modids.json"
    if not loc.exists() or not cache.exists():
        return []
    mods = json.loads(cache.read_text())
    ids = {"minecraft"} | {i for e in mods.values() for i in e.get("provides", {})}
    # Datapack-style jars register structures under a namespace that is not their mod id
    # ("_namespaces": {"igcah": "create-hangars"}); the slug must be in modids.json.
    errs = []
    for ns, slug in json.loads(loc.read_text()).get("_namespaces", {}).items():
        if slug in mods:
            ids.add(ns)
        else:
            errs.append(f"locate.json: _namespaces maps {ns!r} to {slug!r}, which is not in the pack")
    n = 0
    for dim, sids in json.loads(loc.read_text()).items():
        if dim.startswith("_"):
            continue
        for rid in [dim] + sids:
            ns = rid.removeprefix("biome:").lstrip("#").split(":")[0]  # "#ns:tag" locates any structure in the tag
            if ":" not in rid or ns not in ids:
                errs.append(f"locate.json: {rid} uses namespace {ns!r}, which no jar in the pack provides")
        n += len(sids)
    # structure and biome quest tasks must be listed here too, so the boot test's /locate proves they generate
    # (biomes as "biome:ns:id")
    listed = {sid for k, v in json.loads(loc.read_text()).items() if not k.startswith("_") for sid in v}
    for qf in sorted((pack_dir / "quests").glob("*.json")):
        for sid in re.findall(r'"structure": "([^"]+)"', qf.read_text()):
            if sid not in listed:
                errs.append(f"{qf.name}: structure task {sid} is not in locate.json, so no boot checks it exists")
        for sid in re.findall(r'"biome": "([^"]+)"', qf.read_text()):
            if f"biome:{sid}" not in listed:
                errs.append(f"{qf.name}: biome task {sid} is not in locate.json (as biome:{sid}), "
                            "so no boot checks it generates")
    print(f"      locate.json: {n} structures and biomes in {sum(1 for k in json.loads(loc.read_text()) if not k.startswith('_'))} dimensions")
    return errs

# Files rewritten by scripts keep a fixed indent; a reformat (e.g. json.dumps with the default
# indent) rewrites every line and buries the real change in the diff.
HOUSE_INDENT = {"pack.json": 2, "shots.json": 1}


def check_format(pack_dir):
    errs = []
    for name, indent in HOUSE_INDENT.items():
        f = pack_dir / name
        if not f.exists():
            continue
        text = f.read_text()
        if json.dumps(json.loads(text), indent=indent, ensure_ascii=False) + "\n" != text:
            errs.append(f"{name}: not in house format (json.dumps indent={indent}, ensure_ascii=False, trailing newline)")
    return errs

# NeoForge 21.1 biome modifier codecs: a wrong field name crashes world load ("No key ... in MapLike").
BIOME_MODIFIER_KEYS = {
    "neoforge:none": set(),
    "neoforge:add_features": {"biomes", "features", "step"},
    "neoforge:remove_features": {"biomes", "features", "steps"},
    "neoforge:add_spawns": {"biomes", "spawners"},
    "neoforge:remove_spawns": {"biomes", "entity_types"},
    "neoforge:add_spawn_costs": {"biomes", "entity_types", "spawn_cost"},
    "neoforge:remove_spawn_costs": {"biomes", "entity_types"},
    "neoforge:add_carvers": {"biomes", "carvers", "step"},
    "neoforge:remove_carvers": {"biomes", "carvers", "steps"},
}
BIOME_MODIFIER_OPTIONAL = {"steps"}


def check_biome_modifiers(pack_dir):
    errs = []
    for f in sorted((pack_dir / "overrides").glob("**/data/*/neoforge/biome_modifier/*.json")):
        d = json.loads(f.read_text())
        want = BIOME_MODIFIER_KEYS.get(d.get("type"))
        if want is None:
            continue  # a mod's own modifier type; can't check it here
        got = set(d) - {"type"}
        rel = f.relative_to(pack_dir)
        if got - want:
            errs.append(f"{rel}: unknown field(s) {sorted(got - want)} for {d['type']} (expects {sorted(want)})")
        if want - BIOME_MODIFIER_OPTIONAL - got:
            errs.append(f"{rel}: missing field(s) {sorted(want - BIOME_MODIFIER_OPTIONAL - got)} for {d['type']}")
    return errs

def is_relative_stop(stop):
    """A stop whose first teleport is relative to the player (`at @p`, `tp @p ~`) lands wherever the
    previous stop left the player, not at a fixed or located spot."""
    for c in stop.get("commands", []):
        if re.search(r"\btp @p\b", c):
            return "at @p" in c or bool(re.search(r"\btp @p ~", c))
    return False


def check_shot_order(pack_dir):
    """Warn when a player-relative stop follows a stop that moved the player away (a located or
    absolute teleport): it then shoots wherever that stop ended, not spawn (2026-12-08 rain slip)."""
    f = pack_dir / "shots.json"
    if not f.exists():
        return []
    shots, warns = json.loads(f.read_text()).get("shots", []), []
    for prev, cur in zip(shots, shots[1:]):
        if is_relative_stop(cur) and not is_relative_stop(prev):
            warns.append(f"shots.json: '{cur['name']}' is relative to the player but follows '{prev['name']}', "
                         f"which moves the player away; move it above the first located or absolute stop")
    return warns

RENDER_DISTANCE = 5  # chunks; client_shots.py OPTIONS


def check_camera_reach(pack_dir):
    """Warn when a located stop's camera sits farther from its target than the client draws.

    Reads the last `positioned <target> ... tp @p ~dx ~dy ~dz` command of each stop; a horizontal offset over
    16 x render distance shows empty sky or fog (2026-12-09 Sky Village miss)."""
    f = pack_dir / "shots.json"
    if not f.exists():
        return []
    warns, limit = [], 16 * RENDER_DISTANCE
    for s in json.loads(f.read_text()).get("shots", []):
        for c in s.get("commands", []):
            m = re.search(r"positioned \S+ \S+ \S+ .*?tp @p ~(-?[\d.]*) ~-?[\d.]* ~(-?[\d.]*)", c)
            if not m:
                continue
            dx, dz = (float(g) if g not in ("", "-") else 0.0 for g in m.groups())
            if (dist := (dx * dx + dz * dz) ** 0.5) > limit:
                warns.append(f"shots.json: '{s['name']}' camera is {dist:.0f} blocks from its target, past the "
                             f"client's {limit}-block render distance; move it closer")
    return warns

EYE = 1.62  # spectator eye height: `facing` aims from the eyes, yaw/pitch should match


def _axis(cam, tgt, anchor):
    """(camera, target) on one axis as numbers relative to the execute anchor, or None."""
    def rel(tok):
        if tok.startswith("~"):
            return float(tok[1:] or 0)
        if anchor is not None and tok == anchor:
            return 0.0
        if anchor is not None and re.fullmatch(r"-?[\d.]+", tok) and re.fullmatch(r"-?[\d.]+", anchor):
            return float(tok) - float(anchor)
        return None
    if re.fullmatch(r"-?[\d.]+", cam) and re.fullmatch(r"-?[\d.]+", tgt):
        return float(cam), float(tgt)
    c, g = rel(cam), rel(tgt)
    return None if c is None or g is None else (c, g)


def facing_to_rotation(cmd):
    """Rewrite `tp @p <pos> facing <pos>` as `tp @p <pos> <yaw> <pitch>`; None if there is no facing
    or it can't be worked out. `facing` does not turn the tour's spectator: the 2026-12-19 kitchen deck
    and the 2026-12-20 ladder decks kept the previous stop's yaw. Explicit yaw/pitch does turn it."""
    m = re.search(r"tp @p (\S+) (\S+) (\S+) facing (\S+) (\S+) (\S+)\s*$", cmd)
    if not m:
        return None
    anchors = re.findall(r"positioned (\S+) (\S+) (\S+)", cmd[: m.start()])
    anchor = anchors[-1] if anchors else (None, None, None)
    axes = [_axis(m[i + 1], m[i + 4], anchor[i]) for i in range(3)]
    if None in axes:
        return None
    dx, dy, dz = (g - c for c, g in axes)
    dy -= EYE
    yaw = -math.degrees(math.atan2(dx, dz))
    pitch = -math.degrees(math.atan2(dy, math.hypot(dx, dz)))
    yaw, pitch = round(yaw, 1) + 0.0, round(pitch, 1) + 0.0  # no "-0.0"
    return f"{cmd[: m.start()]}tp @p {m[1]} {m[2]} {m[3]} {yaw} {pitch}"


def check_facing(pack_dir):
    """Error for every tour teleport that still uses `facing` (see facing_to_rotation)."""
    f = pack_dir / "shots.json"
    if not f.exists():
        return []
    errs = []
    for s in json.loads(f.read_text()).get("shots", []):
        for c in s.get("commands", []):
            if re.search(r"tp @p .* facing ", c):
                fix = facing_to_rotation(c)
                errs.append(f"shots.json: '{s['name']}' aims with `facing`, which the spectator ignores; use "
                            + (f"yaw/pitch: {fix.split('tp @p ', 1)[1]}" if fix else "explicit yaw/pitch"))
    return errs

MAX_MODS, MAX_JAR_MB = 350, 40


def check_size(pack, modids):
    """Pack size cap (docs/mission.md, 2026-12-12): at most MAX_MODS mods, and a jar over MAX_JAR_MB
    needs a "size_reason" in pack.json. Sizes come from modids.json (written by export_packwiz.py);
    a jar without a recorded size is skipped until the next export fills it in."""
    errs = []
    mods = pack.get("mods", [])
    if len(mods) > MAX_MODS:
        errs.append(f"{len(mods)} mods is over the {MAX_MODS}-mod cap; replace a mod instead of adding one")
    for m in mods:
        size = modids.get(m["slug"], {}).get("size")
        if size and size > MAX_JAR_MB * 1024 * 1024 and not m.get("size_reason"):
            errs.append(f"{m['slug']}: jar is {size / 1048576:.0f} MB, over {MAX_JAR_MB} MB; add a size_reason")
    return errs


def main():
    bad = 0
    for p in sorted(pathlib.Path("packs").glob("*/pack.json")):
        pack, errs = check(p)
        errs += check_locate(p.parent)
        errs += check_layout(p.parent)
        ids = p.parent / "modids.json"
        errs += check_size(pack, json.loads(ids.read_text()) if ids.exists() else {})
        errs += check_format(p.parent)
        errs += check_biome_modifiers(p.parent)
        errs += check_facing(p.parent)
        for w in check_shot_order(p.parent) + check_camera_reach(p.parent):
            print(f"WARN {w}")
        status = "FAIL" if errs else "ok"
        print(f"{status}  {p.parent.name}  ({pack.get('minecraft')}, {pack.get('loader')}, {len(pack.get('mods', []))} mods)")
        for e in errs:
            print(f"      - {e}")
        bad += bool(errs)
    # a daily doc whose boot test never ran still says BOOT_RESULTS; warn (not fail) so the next run fills it in
    for d in sorted(pathlib.Path("docs").glob("ideas-*.md")):
        if "BOOT_RESULTS" in d.read_text().splitlines():
            print(f"WARN {d}: boot results never filled in (run scripts/boot_test.py and replace BOOT_RESULTS)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

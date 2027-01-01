"""Find new data errors in a server log: recipes, loot tables, tags and advancements that never loaded.

The game skips a broken recipe or loot table and starts anyway, so "BOOT OK" says nothing about them: the Meka-Bow
could not be crafted and bastion chests had no My Nether's Delight loot for weeks (found 2026-12-26).
packs/<name>/known_errors.json lists the ones we looked at and decided to leave ({"match": regex, "why": ...});
boot_test.py fails on any other. Only the loggers in DATA_LOGGERS count: other mods log network timeouts and
harmless noise as errors, which would fail the boot at random.
"""
import json, re

DATA_LOGGERS = {"RecipeManager", "LootDataType", "TagLoader", "AdvancementTree", "ServerAdvancementManager",
                "SimpleJsonResourceReloadListener", "LootModifierManager"}

# both the console's "[minecraft/RecipeManager]" and latest.log's "[net.minecraft...RecipeManager/]"
LINE_RE = re.compile(r"/(ERROR|FATAL|WARN)\] \[([^\]]*)\]: (.*)")

# NeoForge only warns when it drops a loot modifier
WARN_RE = re.compile(r"Could not decode GlobalLootModifier ")


def data_error(line):
    """The message of a data error line, or None for any other line."""
    m = LINE_RE.search(line)
    if not m:
        return None
    level, logger, msg = m[1], re.split(r"[./]", m[2].rstrip("/"))[-1], m[3].rstrip()
    if level == "WARN":
        return msg if WARN_RE.match(msg) else None
    return msg if logger in DATA_LOGGERS else None


def load_known(path, key="errors"):
    """[(compiled regex, entry)] from a list in known_errors.json; every entry needs a match and a why."""
    if not path.exists():
        return []
    entries = json.loads(path.read_text()).get(key, [])
    for e in entries:
        if not e.get("match") or not e.get("why"):
            raise ValueError(f"{path.name}: entry needs both match and why: {e}")
    return [(re.compile(e["match"]), e) for e in entries]


def split_errors(messages, known):
    """(new messages without repeats, known entries that matched nothing)."""
    new, seen = [], set()
    for msg in messages:
        hits = [i for i, (rx, _) in enumerate(known) if rx.search(msg)]
        seen.update(hits)
        if not hits and msg not in new:
            new.append(msg)
    return new, [e for i, (_, e) in enumerate(known) if i not in seen]


def report(messages, known):
    """Print new and outdated errors; True if any error is new."""
    new, gone = split_errors(messages, known)
    for e in gone:
        print(f"  known error no longer logged, remove it from known_errors.json: {e['match']}")
    if new:
        print("DATA ERROR FAIL (fix these, or add them to packs/<name>/known_errors.json with a why):\n  "
              + "\n  ".join(m[:400] for m in new))
    else:
        print(f"  data errors: {len(messages)} logged, all known")
    return bool(new)

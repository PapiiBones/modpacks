#!/usr/bin/env python3
"""Build the FTB Quests book from packs/<name>/quests/*.json.

Usage: python3 scripts/build_quests.py [pack-name]   (default: bones-ascension)

Each quests/NN-<chapter>.json is one chapter (NN sets the order). This writes
the FTB Quests 2101.x (version 13) files into
packs/<name>/overrides/config/ftbquests/quests/:

  data.snbt, chapter_groups.snbt, chapters/<chapter>.snbt, lang/en_us.snbt

Titles and descriptions go in lang/en_us.snbt, which is where FTB Quests 2101
keeps them. Object ids are derived from the chapter file name and quest keys,
so they stay the same across runs and players keep their progress.
export_packwiz.py runs this first and ships overrides/ to Prism.

Chapter JSON:
  {"title": "...", "subtitle": "...", "icon": "mod:item",
   "quests": [{"key": "k", "title": "...", "subtitle": "...", "desc": ["..."],
               "icon": "mod:item", "x": 0, "y": 0, "deps": ["other-key"],
               "shape": "hexagon", "size": 1.5, "optional": false,
               "tasks": [{"item": "mod:item", "count": 1} | {"checkmark": "label"}
                         | {"dimension": "minecraft:the_nether"}
                         | {"structure": "ad_astra:moon_dungeon"}  (must also be in locate.json)
                         | {"biome": "nyctophobia:haunted_forest"}
                         | {"advancement": "minecraft:story/root"}
                         | {"kill": "minecraft:zombie", "count": 5}],
               "rewards": [{"xp": 50} | {"levels": 5} | {"item": "mod:item", "count": 1}
                           | {"table": "boss-bounty"}]}]}
A quest's "deps" may name a quest in an earlier chapter as "chapter-file:key".

Reward tables: quests/tables/<name>.json, written to reward_tables/<name with _ for ->.snbt.
A quest reward {"table": "<name>"} rolls it (FTB Quests "random" reward).
  {"title": "...", "loot_size": 1,
   "rewards": [{"item": "mod:item", "count": 1, "weight": 10} | {"xp": 100, "weight": 5}]}
"""
import hashlib, json, pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE_VERSION = 13  # BaseQuestFile.VERSION in ftb-quests-neoforge-2101.1.x
FILE_ID = "0000000000000001"  # the quest file object always has id 1


def qid(*parts):
    """Stable 16-hex-digit object id (top bit clear, never zero)."""
    h = int(hashlib.sha256("/".join(parts).encode()).hexdigest()[:16], 16) & 0x7FFFFFFFFFFFFFFF
    return f"{h or 1:016X}"


class Long(int):
    """SNBT long (written with an L suffix)."""


def snbt(v, ind=0):
    pad, inner = "\t" * ind, "\t" * (ind + 1)
    if isinstance(v, Long):
        return f"{int(v)}L"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return f"{v}d"
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, list):
        if not v:
            return "[ ]"
        if all(not isinstance(x, (dict, list)) for x in v):
            return "[" + ", ".join(snbt(x) for x in v) + "]"
        return "[\n" + "\n".join(inner + snbt(x, ind + 1) for x in v) + "\n" + pad + "]"
    if isinstance(v, dict):
        if not v:
            return "{ }"
        lines = []
        for k in sorted(v):
            key = k if re.fullmatch(r"[A-Za-z0-9_.+-]+", k) else json.dumps(k)
            lines.append(f"{inner}{key}: {snbt(v[k], ind + 1)}")
        return "{\n" + "\n".join(lines) + "\n" + pad + "}"
    raise TypeError(type(v))


def stack(item):
    # FTB Quests keeps the amount on the task/reward ("count"), the stack itself is always 1
    return {"id": item, "count": 1}


def task(t, oid):
    if "item" in t:
        return {"id": oid, "type": "item", "item": stack(t["item"]), "count": Long(t.get("count", 1))}
    if "checkmark" in t:
        return {"id": oid, "type": "checkmark"}
    if "dimension" in t:
        return {"id": oid, "type": "dimension", "dimension": t["dimension"]}
    if "structure" in t:
        return {"id": oid, "type": "structure", "structure": t["structure"]}
    if "biome" in t:
        return {"id": oid, "type": "biome", "biome": t["biome"]}
    if "advancement" in t:
        return {"id": oid, "type": "advancement", "advancement": t["advancement"], "criterion": ""}
    if "kill" in t:
        return {"id": oid, "type": "kill", "entity": t["kill"], "value": Long(t.get("count", 1))}
    raise ValueError(f"unknown task {t}")


def reward(r, oid, tables=None):
    if "table" in r:
        if tables is None or r["table"] not in tables:
            raise ValueError(f"unknown reward table {r['table']}")
        return {"id": oid, "type": "random", "table_id": Long(int(qid("table", r["table"]), 16))}
    if "xp" in r:
        return {"id": oid, "type": "xp", "xp": r["xp"]}
    if "levels" in r:
        return {"id": oid, "type": "xp_levels", "xp_levels": r["levels"]}
    if "item" in r:
        out = {"id": oid, "type": "item", "item": stack(r["item"])}
        if r.get("count", 1) != 1:
            out["count"] = r["count"]
        return out
    raise ValueError(f"unknown reward {r}")


def build(name):
    src = ROOT / "packs" / name / "quests"
    if not src.is_dir():
        return []
    out = ROOT / "packs" / name / "overrides" / "config" / "ftbquests" / "quests"
    if out.exists():
        shutil.rmtree(out)
    (out / "chapters").mkdir(parents=True)
    (out / "lang").mkdir()

    tables = {f.stem: json.loads(f.read_text()) for f in sorted((src / "tables").glob("*.json"))}

    files = sorted(src.glob("*.json"))
    chapters = [(re.sub(r"^\d+-", "", f.stem).replace("-", "_"), json.loads(f.read_text())) for f in files]
    known = {(c, q["key"]) for c, ch in chapters for q in ch["quests"]}
    lang, errors = {}, []

    for order, (cname, ch) in enumerate(chapters):
        cid = qid(cname)
        lang[f"chapter.{cid}.title"] = ch["title"]
        if ch.get("subtitle"):
            lang[f"chapter.{cid}.chapter_subtitle"] = [ch["subtitle"]]
        quests = []
        for q in ch["quests"]:
            key = q["key"]
            oid = qid(cname, key)
            deps = []
            for d in q.get("deps", []):
                dc, dk = d.split(":", 1) if ":" in d else (cname, d)
                dc = dc.replace("-", "_")
                if (dc, dk) not in known:
                    errors.append(f"{cname}:{key}: unknown dependency {d}")
                deps.append(qid(dc, dk))
            obj = {
                "id": oid, "x": float(q.get("x", 0)), "y": float(q.get("y", 0)),
                "dependencies": deps,
                "tasks": [task(t, qid(cname, key, "task", str(i))) for i, t in enumerate(q["tasks"])],
                "rewards": [reward(r, qid(cname, key, "reward", str(i)), tables) for i, r in enumerate(q.get("rewards", []))],
            }
            if not obj["tasks"]:
                errors.append(f"{cname}:{key}: no tasks")
            for k in ("shape", "size", "optional"):
                if k in q:
                    obj[k] = float(q[k]) if k == "size" else q[k]
            if q.get("icon"):
                obj["icon"] = stack(q["icon"])
            quests.append(obj)
            lang[f"quest.{oid}.title"] = q["title"]
            if q.get("subtitle"):
                lang[f"quest.{oid}.quest_subtitle"] = q["subtitle"]
            if q.get("desc"):
                lang[f"quest.{oid}.quest_desc"] = q["desc"]
            for i, t in enumerate(q["tasks"]):
                if isinstance(t.get("checkmark"), str):
                    lang[f"task.{qid(cname, key, 'task', str(i))}.title"] = t["checkmark"]
        if len({q["key"] for q in ch["quests"]}) != len(ch["quests"]):
            errors.append(f"{cname}: duplicate quest keys")
        chapter = {
            "id": cid, "filename": cname, "group": "", "order_index": order,
            "icon": stack(ch["icon"]), "default_quest_shape": "", "default_hide_dependency_lines": False,
            "quest_links": [], "images": [], "quests": quests,
        }
        (out / "chapters" / f"{cname}.snbt").write_text(snbt(chapter) + "\n")

    if tables:
        (out / "reward_tables").mkdir()
    for order, (tname, t) in enumerate(tables.items()):
        tid = qid("table", tname)
        rewards = []
        for i, r in enumerate(t["rewards"]):
            w = float(r.get("weight", 1))
            entry = reward({k: v for k, v in r.items() if k != "weight"}, qid("table", tname, "reward", str(i)))
            entry["weight"] = w
            rewards.append(entry)
        if not rewards:
            errors.append(f"table {tname}: no rewards")
        table = {
            "id": tid, "order_index": order, "loot_size": int(t.get("loot_size", 1)),
            "empty_weight": 0.0, "hide_tooltip": False, "use_title": True, "rewards": rewards,
        }
        if t.get("icon"):
            table["icon"] = stack(t["icon"])
        # FTB Quests only keeps [a-z0-9_] file names; any other name makes it re-save the table as a copy
        (out / "reward_tables" / f"{tname.replace('-', '_')}.snbt").write_text(snbt(table) + "\n")
        lang[f"reward_table.{tid}.title"] = t["title"]

    data = {
        "version": FILE_VERSION, "default_reward_team": False,
        "default_consume_items": False, "default_autoclaim_rewards": "disabled",
        "default_quest_shape": "circle", "default_quest_disable_jei": False, "emergency_items_cooldown": 300,
        "drop_loot_crates": False, "disable_gui": False, "grid_scale": 0.5, "pause_game": False,
        "lock_message": "", "progression_mode": "linear", "drop_book_on_death": False,
        "icon": stack("ftbquests:book"),
    }
    (out / "data.snbt").write_text(snbt(data) + "\n")
    (out / "chapter_groups.snbt").write_text(snbt({"chapter_groups": []}) + "\n")
    lang[f"file.{FILE_ID}.title"] = json.loads((ROOT / "packs" / name / "pack.json").read_text())["name"]
    (out / "lang" / "en_us.snbt").write_text(snbt(lang) + "\n")
    print(f"quests: {len(chapters)} chapters, {sum(len(c['quests']) for _, c in chapters)} quests, {len(tables)} reward tables -> {out.relative_to(ROOT)}")
    return errors


def main():
    errors = build(sys.argv[1] if len(sys.argv) > 1 else "bones-ascension")
    for e in errors:
        print(f"FAIL {e}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()

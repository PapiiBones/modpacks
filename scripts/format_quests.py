#!/usr/bin/env python3
"""Format (and optionally edit) the questbook source in packs/<name>/quests/.

Usage:
  python3 scripts/format_quests.py [pack-name]            # rewrite every quests/*.json in house style
  python3 scripts/format_quests.py [pack-name] --check    # exit 1 if any file is not formatted
  python3 scripts/format_quests.py [pack-name] --add CHAPTER QUEST.json [--after KEY]
      # append the quest object in QUEST.json (or "-" for stdin) to quests/NN-CHAPTER.json

House style: one quest per block, head fields on the first line, then "icon",
"desc", "tasks" and "rewards" each on their own line. Editing quest files with
json.load + this formatter replaces the throwaway patch scripts of earlier runs.
"""
import argparse, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
HEAD = ["key", "title", "subtitle", "shape", "size", "x", "y", "deps", "optional"]
TAIL = ["icon", "desc", "tasks", "rewards"]


def j(v):
    return json.dumps(v, ensure_ascii=False)


def fmt_quest(q):
    head = [k for k in HEAD if k in q] + [k for k in q if k not in HEAD and k not in TAIL]
    lines = ["    {" + ", ".join(f"{j(k)}: {j(q[k])}" for k in head)]
    if "icon" in q:
        lines.append(f'     "icon": {j(q["icon"])}')
    if "desc" in q:
        lines.append(f'     "desc": {j(q["desc"])}')
    for k in ("tasks", "rewards"):
        if k in q:
            lines.append(f"     {j(k)}: {j(q[k])}")
    return ",\n".join(lines) + "}"


def fmt_chapter(ch):
    out = ["{"]
    for k in ch:
        if k != "quests":
            out.append(f"  {j(k)}: {j(ch[k])},")
    out.append('  "quests": [')
    out.append(",\n".join(fmt_quest(q) for q in ch.get("quests", [])))
    out.append("  ]")
    out.append("}")
    return "\n".join(out) + "\n"


def fmt_table(t):
    out = ["{"]
    keys = [k for k in t if k != "rewards"]
    for k in keys:
        out.append(f"  {j(k)}: {j(t[k])},")
    out.append('  "rewards": [')
    out.append(",\n".join("    " + j(r) for r in t.get("rewards", [])))
    out.append("  ]")
    out.append("}")
    return "\n".join(out) + "\n"


def chapter_file(src, chapter):
    hits = [f for f in src.glob("*.json") if f.stem.split("-", 1)[-1] == chapter or f.stem == chapter]
    if len(hits) != 1:
        sys.exit(f"no single quests/NN-{chapter}.json (found {[h.name for h in hits]})")
    return hits[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack", nargs="?", default="bones-ascension")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--add", nargs=2, metavar=("CHAPTER", "QUEST_JSON"))
    ap.add_argument("--after", help="insert after this quest key instead of at the end")
    a = ap.parse_args()
    src = ROOT / "packs" / a.pack / "quests"

    if a.add:
        f = chapter_file(src, a.add[0])
        ch = json.loads(f.read_text())
        raw = sys.stdin.read() if a.add[1] == "-" else pathlib.Path(a.add[1]).read_text()
        new = json.loads(raw)
        new = new if isinstance(new, list) else [new]
        keys = {q["key"] for q in ch["quests"]}
        for q in new:
            if q["key"] in keys:
                sys.exit(f"{f.name}: quest key {q['key']} already exists")
        at = len(ch["quests"])
        if a.after:
            at = next((i + 1 for i, q in enumerate(ch["quests"]) if q["key"] == a.after), None)
            if at is None:
                sys.exit(f"{f.name}: no quest {a.after}")
        ch["quests"][at:at] = new
        f.write_text(fmt_chapter(ch))
        print(f"{f.name}: added {', '.join(q['key'] for q in new)}")
        return 0

    bad = []
    files = [(f, fmt_chapter) for f in sorted(src.glob("*.json"))]
    files += [(f, fmt_table) for f in sorted((src / "tables").glob("*.json"))]
    for f, fn in files:
        text = f.read_text()
        want = fn(json.loads(text))
        if text != want:
            bad.append(f)
            if not a.check:
                f.write_text(want)
    for f in bad:
        print(f"{'unformatted' if a.check else 'formatted'}: {f.relative_to(ROOT)}")
    return 1 if (a.check and bad) else 0


if __name__ == "__main__":
    sys.exit(main())

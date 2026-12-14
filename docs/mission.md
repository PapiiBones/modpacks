# Mission

Build the best, most amazing ultimate modpack. Bones Ascension grows every day; the daily routine always adds to it, and players get each update in Prism Launcher on their next launch.

## Daily rules
1. Check open PRs and `main` first; stack on unmerged work instead of duplicating it.
2. On a **mod day** (see Decisions 2026-12-12), add new mods. Add them to `pack.json` (Modrinth slug, or `"source": "curseforge"` plus `"cf_id"`), each with a `why` that fits a progression chapter.
3. Improve, not just add: fix slugs, resolve conflicts, trim duplicates, and keep performance and stability healthy.
4. Run the unit tests (`python3 -m unittest discover -s scripts -p 'test_*.py'`), `python3 scripts/validate.py`, `python3 scripts/export_packwiz.py` and `python3 scripts/boot_test.py` (needs Java 21; the server must reach `Done`). The exporter locks every mod to an exact file and fails on a missing build or a missing required dependency; fix every FAIL before pushing. Commit the regenerated `packs/<name>/packwiz/` and `overrides/`. Check that the boot test's `Loaded ... chapters, ... quests` line matches the quest JSON.
5. Run `python3 scripts/build_prism.py` only when the Prism instance itself changes (Minecraft/NeoForge version, RAM, pack URL). Mod changes need no new zip.
   Re-run `export_packwiz.py` right before the final push (a 48 h hold can expire mid-run), and never while `client_shots.py` or `boot_test.py` is reading `packwiz/`.
6. Run `python3 scripts/client_shots.py` (after `boot_test.py`) for screenshots of what changed; put new stops at the top of `shots.json`.
7. Write `docs/ideas-YYYY-MM-DD.md` with what was added, what was checked and skipped, new ideas, and a short retrospective.
8. Open a draft PR and notify the owner. Once it is merged to `main`, Prism picks it up on the next launch.

## How Prism updates
The Prism instance (`packs/bones-ascension/prism/Bones-Ascension.zip`) runs packwiz-installer before every launch. It reads `packs/bones-ascension/packwiz/pack.toml` on `main` and downloads only what changed. packwiz-installer cannot log in to GitHub, so the pack URL must be public (see the README).

## Decisions (2026-11-01)
- **Recipe viewer: EMI, not JEI.** Done in 0.7.0; no pack mod requires JEI.
- **Launcher: Prism + packwiz.** `export_packwiz.py` is the lockfile (replaces the planned `scripts/lock.py`).
- **Botania dropped**: it has no 1.21.1 release. Occultism fills the magic slot.
- **NeoForge is pinned** in `pack.json` (`loader_version`). Bump it on purpose, then rebuild the Prism zip.
- **Chapters, in build order:** Power Grid, then Logistics, Economy, Programming (CC: Tweaked), Exploration/Dungeons. Power Grid first because it gates Mekanism.
- **Tooling order:** CI running `validate.py` + `export_packwiz.py`, then a server pack export (packwiz-installer with `-s server`).
- **Launch testing:** CI does a headless dedicated-server boot smoke test once CI exists. Client-side checks stay manual.
- **Per-mod chapter tags:** add a `chapter` field to every mod in `pack.json`; `validate.py` will require it.
- **Config tuning:** after the first successful server boot; `almostunified` priorities and Create/Mekanism power balance first.
- **Questbook:** build our own FTB Quests chapters as SNBT in the pack, one chapter per run, in the order above.
- **Bones Core:** archive it (Fabric-only, no use in a NeoForge pack) unless the owner objects.
- **Vanilla+ variant:** postponed until the shared `lists/*.json` split exists.

## Decisions (2026-11-15)
- **Questbook source is JSON**: `packs/<name>/quests/NN-<chapter>.json`, built to SNBT by `scripts/build_quests.py` with stable ids (progress survives rebuilds). Daily runs add or extend one chapter alongside new mods.
- **Configs ship through `overrides/`**: the exporter mirrors it into `packwiz/` as plain index entries.

## Decisions (2026-12-12)
- **Merging:** the owner merges. When the daily PR is merged, the next run closes any older open PR whose commits are all in `main`, with a one-line comment.
- **Size cap:** at most **350 mods**, and any jar over **40 MB** needs a `size_reason` in `pack.json`. `validate.py` enforces both (sizes come from `modids.json`). Past the cap, a new mod has to replace an old one.
- **Alternating days:** a mod day (new mods plus their quests), then a polish day (no new mods: quests for mods that have none, configs, recipe balance, fixes like the Sky Village height). **Sunday is always a polish day** and runs the full screenshot tour. Other days shoot only new or changed stops, newest first.
- **RAM:** 8 GB is the stated minimum for players (`recommended_ram_gb` 8). Keep the pack under it; don't raise it.
- **Screenshots:** newest shots first; old stops are re-taken weekly (Sunday). Later: a scripted progression run that builds each milestone in a test world and shoots it.
- **Owner picks on the waiting list:**
  - Yes: Distant Horizons (optional client mod, **off by default**), Repurposed Structures and Born in Chaos. Add them on the next mod day, within the cap.
  - No: Apotheosis (+ Gateways), Oritech, MineColonies and End Remastered.

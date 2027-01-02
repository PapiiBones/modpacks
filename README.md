# modpacks

Our own Minecraft modpacks, played through Prism Launcher.

## Packs

| Pack | MC | Loader | Idea |
|---|---|---|---|
| [Bones Ascension](packs/bones-ascension/pack.json) | 1.21.1 | NeoForge 21.1.265 | FTB-style tech + magic + exploration with a questbook, 339 mods (plan: [docs](docs/bones-ascension-progression.md), rules: [mission](docs/mission.md)) |

## Play it in Prism Launcher

1. Download [`packs/bones-ascension/prism/Bones-Ascension.zip`](packs/bones-ascension/prism/Bones-Ascension.zip).
2. In Prism: **Add Instance > Import**, pick the zip.
3. Launch with at least **8 GB** of RAM for the instance (the zip sets this). Before every launch Prism runs packwiz-installer, which syncs the mods to the latest `main`. The first launch downloads all 339 mods (several GB). The FTB mods come through the CurseForge API, so packwiz-installer may ask you to confirm them.

**The pack URL must stay public.** packwiz-installer cannot log in to GitHub. This repo is public, so it works as it is. If the repo ever goes private, step 3 gets a 404: mirror `packs/bones-ascension/packwiz/` somewhere public and rebuild the zip with `python3 scripts/build_prism.py bones-ascension <public pack.toml URL>`.

## Layout

- `packs/<name>/pack.json`: the source of truth (mods by slug, with source, side, category, chapter and reason; `loader_version` pins NeoForge)
- `packs/<name>/quests/NN-<chapter>.json`: the FTB Quests book, one readable JSON file per chapter (titles, descriptions, tasks, rewards, layout). `scripts/build_quests.py` turns it into SNBT. Edit the JSON, not the SNBT: in-game edits get overwritten on the next launch.
- `packs/<name>/overrides/`: files shipped into the instance as-is (`config/...`). The questbook SNBT is generated into `overrides/config/ftbquests/`; hand-written configs such as `config/ftbultimine-server.snbt` live beside it.
- `packs/<name>/packwiz/`: generated packwiz pack, every mod locked to an exact file and hash. Don't edit it by hand.
- `packs/<name>/prism/`: generated Prism instance zip
- `scripts/validate.py`: checks the manifests
- `scripts/export_packwiz.py`: builds the quests, copies `overrides/` in, regenerates `packwiz/` from `pack.json`, and fails on missing builds, missing required dependencies, or a jar whose own `neoforge.mods.toml` needs a mod id the pack lacks or declares a pack mod incompatible (cached in `packs/<name>/modids.json`, commit it; `--drift` warns about newer CurseForge copies, `--diff` lists the version bumps since HEAD)
- `scripts/boot_test.py`: boots the committed pack (mods and overrides) as a headless NeoForge dedicated server, fails on any mod-loading crash, prints the FTB Quests load line, and runs `/locate` for every boss arena in `packs/<name>/locate.json`, one at a time (also runs in CI)
- `scripts/format_quests.py`: formats the questbook JSON in house style (`--check` runs in CI) and appends quests with `--add CHAPTER quest.json`
- `scripts/candidates.py`: checks candidate Modrinth slugs for a build on the pack's Minecraft version and loader, and lists required dependencies the pack lacks
- `scripts/build_prism.py`: regenerates the Prism zip (only needed when Minecraft/NeoForge, RAM or the pack URL changes)
- `scripts/boot_test.py`: headless dedicated-server boot (CI runs it)
- `scripts/link_check.py`: finds add-ons that call methods of Create, Mekanism, AE2, Ars Nouveau, Iron's Spells, Malum or Farmer's Delight that no longer exist (they boot fine and crash later); `boot_test.py` runs it
- `scripts/log_errors.py`: used by `boot_test.py`; fails the boot on a recipe, loot table, tag or advancement that does not load, unless `packs/<name>/known_errors.json` lists it with a reason
- `scripts/client_shots.py`: launches the real client in a virtual display and screenshots the tour in `packs/<name>/shots.json` into `docs/screenshots/<date>/`
- `mods/bonescore`: optional custom Fabric mod (untested skeleton)

FTB mods are CurseForge-only and are listed by `cf_id`; everything else comes from Modrinth.

# modpacks

Our own Minecraft modpacks, played through Prism Launcher.

## Packs

| Pack | MC | Loader | Idea |
|---|---|---|---|
| [Bones Ascension](packs/bones-ascension/pack.json) | 1.21.1 | NeoForge 21.1.265 | FTB-style tech + magic + exploration with a questbook, 149 mods (plan: [docs](docs/bones-ascension-progression.md), rules: [mission](docs/mission.md)) |

## Play it in Prism Launcher

1. Download [`packs/bones-ascension/prism/Bones-Ascension.zip`](packs/bones-ascension/prism/Bones-Ascension.zip).
2. In Prism: **Add Instance > Import**, pick the zip.
3. Launch. Before every launch Prism runs packwiz-installer, which syncs the mods to the latest `main`. The first launch downloads all 149 mods. The FTB mods come through the CurseForge API, so packwiz-installer may ask you to confirm them.

**The pack URL must be public.** packwiz-installer cannot log in to GitHub, and this repo is private, so step 3 gets a 404 until one of these is done:
- make this repo public, or
- mirror `packs/bones-ascension/packwiz/` somewhere public (a small public repo or GitHub Pages) and rebuild the zip: `python3 scripts/build_prism.py bones-ascension <public pack.toml URL>`.

## Layout

- `packs/<name>/pack.json`: the source of truth (mods by slug, with source, side, category, chapter and reason; `loader_version` pins NeoForge)
- `packs/<name>/packwiz/`: generated packwiz pack, every mod locked to an exact file and hash. Don't edit it by hand.
- `packs/<name>/prism/`: generated Prism instance zip
- `scripts/validate.py`: checks the manifests
- `scripts/export_packwiz.py`: regenerates `packwiz/` from `pack.json` and fails on missing builds or missing required dependencies
- `scripts/boot_test.py`: boots the committed pack as a headless NeoForge dedicated server and fails on any mod-loading crash (also runs in CI)
- `scripts/build_prism.py`: regenerates the Prism zip (only needed when Minecraft/NeoForge, RAM or the pack URL changes)
- `mods/bonescore`: optional custom Fabric mod (untested skeleton)

FTB mods are CurseForge-only and are listed by `cf_id`; everything else comes from Modrinth.

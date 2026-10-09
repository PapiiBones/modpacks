# modpacks

Our own Minecraft modpacks (private).

## Packs

| Pack | MC | Loader | Idea |
|---|---|---|---|
| [Bones Ascension](packs/bones-ascension/pack.json) | 1.21.1 | NeoForge | FTB-style tech + magic + exploration with a questbook, 58 mods (plan: [docs](docs/bones-ascension-progression.md)) |

## Layout

- `packs/<name>/pack.json` – manifest per pack (version, loader, mods by slug with source, category and reason)
- `scripts/validate.py` – checks every manifest: `python3 scripts/validate.py`
- `mods/bonescore` – optional custom Fabric mod (untested skeleton)

Slugs are unverified until checked against Modrinth.

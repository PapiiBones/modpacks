# modpacks

Our own Minecraft modpacks (private).

## Packs

| Pack | MC | Loader | Idea |
|---|---|---|---|
| [Bones Adventure](packs/bones-adventure/pack.json) | 1.21.1 | Fabric | Vanilla+ exploration: Terralith, Yung's structures, waystones, smooth FPS |

## Layout

- `packs/<name>/pack.json` – manifest per pack (version, loader, mods by Modrinth slug, category and reason)
- `scripts/validate.py` – checks every manifest: `python3 scripts/validate.py`
- `mods/bonescore` – optional custom Fabric mod (untested skeleton)

Slugs are unverified until checked against Modrinth.

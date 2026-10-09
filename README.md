# modpacks
MCMODs

## Layout

- `packs/<name>/pack.json` – one manifest per modpack (Minecraft version, loader, mod slugs)
- `scripts/validate.py` – checks every manifest: `python3 scripts/validate.py`

Mods are referenced by Modrinth slug.

## Our own mods

- `mods/bonescore` – Fabric 1.21.1 mod (adds the Bone Wand + join message). Build/run with `gradle build` / `gradle runClient` (needs access to maven.fabricmc.net).

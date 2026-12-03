# Bones Ascension – progression and quest plan

Goal: an FTB-style questbook that walks players from a wooden pickaxe to endgame.

| Chapter | Focus | Key mods | Unlocks |
|---|---|---|---|
| 1. Getting Started | Survive, cook, map | Farmer's Delight, Xaero's, Waystones | Backpack, first waystone |
| 2. Brass Age | Kinetics, first automation | Create, Enchantment Industry | Brass, XP automation |
| 3. Dungeon Delving | Structures and bosses | Yung's, Iron's Spells, Terralith | Spellbooks, rare loot |
| 4. Arcane Studies | Spell crafting | Ars Nouveau, Occultism | Glyphs, rituals, spirit automation |
| 5. Industrial Revolution | Power and processing | Immersive Engineering, Create Additions, Powah | Electricity, ore multiplication |
| 6. Digital Storage | Item network | Applied Energistics 2, Sophisticated Storage | Autocrafting |
| 7. Mekanism | Late-game machines | Mekanism + Generators | Fission, fusion, upgraded tools |
| Skyward | Sky dimension, four dungeon bosses | The Aether, Deep Aether | Gravitite and Valkyrie gear; the Sun Spirit gates Ascension |
| 8. Ascension | Endgame capstone | Everything | Final boss quest and rewards |

## Design rules
- Every chapter ends in a reward that unlocks the next, and quests point at recipes in EMI.
- Teams (FTB Teams) share quest progress; chunk claims via FTB Chunks.
- Datapack/KubeJS recipe gating is a later step (e.g. require Create brass before AE2 certus).

## TODO
- Quest files: all chapters done. Chapters 1-8 (0.20.0-0.26.0), the optional Homestead side chapter and Boss Bounty table (0.27.0), and the Ascension finale with the Major Bounty table and the Creative Energy Cube recipe (0.28.0, `packs/bones-ascension/quests/`). Skyward (0.31.0) and the Space Race chapter (0.33.0, Ad Astra; rocket tiers gated by Mekanism, AE2 and the SPS and required for the finale since 0.34.0) were added later. 0.35.0 added an Ice Maze row (Aquamirae), a Forbidden & Arcanus row and Brewin' kegs. Next: balance pass and a server pack.
- Default configs: `overrides/config/` exists (FTB Ultimine done). Still to do: Almost Unified priorities, Create/Mekanism power balance, key bindings.
- Verify FTB set + Botania on CurseForge for 1.21.1 (not on Modrinth); everything else is verified, see below.
- Add shaders / resource packs (e.g. Faithful) if wanted.
- Add a versions lockfile (script idea below).

## Changelog 0.30.0
- Boss spacing datapack (Paxi `bones-worldgen`): Cataclysm cursed pyramid, frosted prison and acropolis, and the BoMD lich tower spawn closer together; the boot test fails any arena beyond 8000 blocks.
- Added `mega`, `mekanismmoremachine`, `dungeons-and-taverns`, `create-railways-navigator` (+ `dragonlib`); 8 new quests (see `docs/ideas-2026-11-25.md`).

## Changelog 0.5.0
- Added `create-new-age`, `create-ore-excavation`, `create-central-kitchen`, `merequester`, `applied-energistics-2-wireless-terminals` (see `docs/ideas-2026-10-31.md`).

## Changelog 0.4.0 (daily review)
- Verified every Modrinth slug for NeoForge 1.21.1 via the API: all 70 Modrinth-sourced mods resolve; the other 8 (Botania + 7 FTB) are CurseForge-only.
- Industrial Foregoing has a Modrinth build (1.21-3.6.39 covers 1.21.1): dropped the CurseForge source.
- Missing dependencies added: `patchouli` (Ars/Botania/IE guidebooks), `titanium` (Industrial Foregoing).
- `almostunified` added: first step on the ore-dupe cleanup from the ideas list (still needs a tag/priority config).
- `ars-creo` (Ars x Create bridge), `yungs-better-jungle-temples`, `yungs-better-end-island` (gives chapter 8 a real stage), `explorers-compass` (finding structures in a pack with 8+ structure mods).
- QoL: `inventory-profiles-next`, `crafting-tweaks`, `better-advancements`.
- Still unresolved: Create Steam 'n' Rails has no Modrinth NeoForge 1.21.1 build (check CurseForge); Alex's Caves and Bosses of Mass Destruction also have none, so don't plan chapters around them.

## Changelog 0.3.0
- Fixed slugs: `ae2`, `createaddition`, `immersiveengineering`; Botania marked CurseForge.
- Removed Create Steam 'n' Rails (see above).
- Added: playeranimator, caelus, kubejs, ftb-xmod-compat, lootr, supplementaries + moonlight, artifacts, better-combat, create-enchantment-industry, chunky.

## Ideas to spitball
- **Lockfile script**: `scripts/lock.py` that resolves each slug to a Modrinth version id + hash for 1.21.1/NeoForge and writes `pack.lock.json`; fails CI on 0 results. The check used today is ~20 lines.
- **Validator in CI**: GitHub Action running `scripts/validate.py` plus the slug check on every PR.
- **Gate with KubeJS**: AE2 needs brass; Mekanism needs IE steel; Ars Nouveau source gems gated behind a Dungeon Delving quest.
- **Cross-mod chapters**: Create Ore Excavation, Create New Age (7 builds for 1.21.1) or Create Nuclear could fill the gap between Brass Age and Industrial Revolution; Create Ender Transmission for logistics.
- **AE2 extensions**: `merequester`, `extended-ae`/`expanded-ae` for chapter 6 endgame, but check balance vs Mekanism.
- **Bones Core**: Fabric skeleton only; port to NeoForge and use for the Ascension final boss/reward item and a custom `/bones` progress command.
- **Second pack**: "Bones Vanilla+" (performance + Terralith + Farmer's Delight + Waystones) reusing the same lists; split category lists into shared `lists/*.json` to avoid copy-paste.
- **Third pack idea**: a short "Bones Skyblock-lite" Create + Ars on a void world, quest-led, 30 mods.
- **Server variant**: add `side: server` extras (FTB Backups, Spark) and a generated server-pack export from `pack.json`.
- **Hardening**: JEI vs EMI: pick one before release (EMI has 13 builds for 1.21.1) rather than shipping both later.

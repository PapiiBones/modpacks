# Bones Ascension – progression and quest plan

Goal: an FTB-style questbook that walks players from a wooden pickaxe to endgame.

| Chapter | Focus | Key mods | Unlocks |
|---|---|---|---|
| 1. Getting Started | Survive, cook, map | Farmer's Delight, Xaero's, Waystones | Backpack, first waystone |
| 2. Brass Age | Kinetics, first automation | Create, Enchantment Industry | Brass, XP automation |
| 3. Dungeon Delving | Structures and bosses | Yung's, Iron's Spells, Terralith | Spellbooks, rare loot |
| 4. Arcane Studies | Spell crafting | Ars Nouveau, Botania | Glyphs, mana automation |
| 5. Industrial Revolution | Power and processing | Immersive Engineering, Create Additions, Powah | Electricity, ore multiplication |
| 6. Digital Storage | Item network | Applied Energistics 2, Sophisticated Storage | Autocrafting |
| 7. Mekanism | Late-game machines | Mekanism + Generators | Fission, fusion, upgraded tools |
| 8. Ascension | Endgame capstone | Everything | Final boss quest and rewards |

## Design rules
- Every chapter ends in a reward that unlocks the next, and quests point at recipes in JEI.
- Teams (FTB Teams) share quest progress; chunk claims via FTB Chunks.
- Datapack/KubeJS recipe gating is a later step (e.g. require Create brass before AE2 certus).

## TODO
- Write the actual quest files (needs FTB Quests running to author in-game).
- Add default configs (`config/`), options, and key bindings.
- Verify every slug, source (some FTB/Industrial Foregoing mods are CurseForge-only) and NeoForge 1.21.1 compatibility.
- Add shaders / resource packs (e.g. Faithful) if wanted.

## Changelog 0.3.0 (daily review)
- Fixed slugs against Modrinth: `ae2`, `createaddition`, `immersiveengineering`; Botania marked CurseForge (no NeoForge 1.21.1 build on Modrinth).
- Removed Create Steam 'n' Rails: no NeoForge 1.21.1 build found on Modrinth. Re-check CurseForge; trains chapter reward needs a replacement.
- Added: playeranimator, caelus (Iron's Spells deps), kubejs, ftb-xmod-compat, lootr, supplementaries + moonlight, artifacts, better-combat, create-enchantment-industry, chunky.

## Ideas to spitball
- Ore-dupe cleanup: Create, Mekanism, IE and Powah all add metals; add a unification mod (find a 1.21.1 NeoForge one) or KubeJS tags.
- A Create-vs-Mekanism gate: AE2 needs brass; Mekanism needs IE steel. Write in KubeJS.
- Bones Core (our own mod) could add the Ascension final boss/reward item; it's Fabric, so port to NeoForge first.
- Second pack: a light "Bones Vanilla+" (performance + Terralith + Farmer's Delight + Waystones) reusing the same lists.
- Verify CurseForge-only mods (IE Foregoing, FTB set) for 1.21.1 and keep a versions lockfile.

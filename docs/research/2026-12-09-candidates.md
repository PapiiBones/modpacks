# Candidate mods, 2026-12-09

For: Bones Ascension 0.44.0 (NeoForge 1.21.1, loader 21.1.265, 264 mods). Research only: nothing here is in `pack.json` yet.

How the candidates were checked:
- `python3 scripts/candidates.py` (Modrinth). It reports the NeoForge 1.21.1 build, its release type and date, downloads, and any required dependencies missing from the pack. Every version id, release type and publish time below was also read from `https://api.modrinth.com/v2/project/{slug}/version?loaders=["neoforge"]&game_versions=["1.21.1"]` (newest entry), and side and licence from `https://api.modrinth.com/v2/project/{slug}`.
- Discovery: `https://api.modrinth.com/v2/search?query={term}&facets=[["categories:neoforge"],["versions:1.21.1"],["project_type:mod"]]` for "aether", "sky islands", "floating islands", "glider", "airship", "sky dimension", "sky", "flight", "computercraft", "peripheral", "redstone logic", "integrated dynamics", "programming", "turtle", "automation-logic", "end dimension", "end biomes", "dragon", "boss", "endgame", "applied energistics", "ae2", "space", "planet", "meteor" and "rocket". Hits already in `pack.json`, or named anywhere in `docs/ideas-*.md` or `docs/research/*.md` (788 backticked slugs), were dropped before review.
- The release jar of each candidate, downloaded from the Modrinth CDN to the session scratchpad (`jars/`). For each jar I read `META-INF/neoforge.mods.toml` (every required dependency and its version range), `assets/*/lang/en_us.json`, worldgen JSON, structure `.nbt` palettes (Create Sky Village, Ember's Floating Islands), advancements and mixin config counts.
- Dependency ranges were compared with the versions in `packs/bones-ascension/modids.json` (`create` 6.0.10, `aeronautics`/`simulated` 1.3.3, `sable` 2.0.6, `geckolib` 4.9.6, `computercraft` 1.122.0, `createbigcannons` 5.11.7, `ae2` 19.2.20, `ae2wtlib` 19.5.1; `fragmentum` 5.6.0 provides `yet_another_config_lib_v3` 3.6.6) and with the pack loader `21.1.265`. No jar's mod id collides with a pack mod id, and no `incompatible` entry in `modids.json` names any new mod id.

Rules applied: a release build (not beta or alpha), newest NeoForge 1.21.1 file published before **2026-12-07** (48 h before today, 2026-12-09), no library the pack doesn't already have, no overlap with a current mod, and a fit with a quest chapter. Skipped by instruction: Apotheosis, Oritech, MineColonies, Distant Horizons, Repurposed Structures, Born in Chaos.

## Thinnest chapters (mods per `chapter` in `pack.json`)

| Chapter | Mods |
|---|---|
| **skyward** | **5** |
| **programming** | **6** |
| **space-race** | **6** |
| ascension | 8 |
| digital-storage | 9 |
| mekanism | 10 |

The others: core 86, getting-started 35, brass-age 28, dungeon-delving 26, homestead 17, industrial-revolution 14, arcane-studies 14. So today's list leans on Skyward, Programming and Space Race, with two Ascension picks.

## Recommended

| # | Slug | Version (NeoForge 1.21.1) | Published | Downloads | Side | Required deps (jar `mods.toml`) | Chapter | Why |
|---|---|---|---|---|---|---|---|---|
| 1 | `aerial-hell` | 0.7.9 (`wAC5NlY6`), release | 2026-11-09 | 46,495 | both (client req, server req) | none beyond neoforge `[21.1.0,)`, minecraft `[1.21.1,1.21.2)` | **skyward** | A second sky dimension (`aerialhell:aerial_hell`, 69 entities, 846 items/blocks) reached through a Stellar Portal built from `aerialhell:stellar_portal_frame_ore`, which a biome modifier adds to `#minecraft:is_overworld`. It has four boss dungeons with kill advancements: Mud Dungeon (`story/kill_mud_boss`), Lunatic Temple (`kill_lunatic_boss`, Lunar Priest), Shadow Catacombs (`kill_lilith_boss`, Lilith) and Golden Nether Prison (`kill_golden_nether_boss`, Chained God). That gives Skyward a second four-boss ladder after the Aether's. Very screenshot-friendly (crystal forests, giant mushrooms, shadow biomes). Caveats: 75 MB jar; licence CC-BY-NC-SA-4.0; a second sky dimension next to the Aether is a design call. |
| 2 | `boss-checklist` | 5.4.0 (`uLMcV8n5`), release | 2026-11-29 | 326,857 | client required, server optional | none (minecraft `[1.21.1]`) | **ascension** (or core) | An in-game list of bosses with models, drops and kill state. Its `assets/boss_checklist/bosses.json` lists 228 bosses, and **50 of them are from mods already in the pack**: Cataclysm (18), Twilight Forest (8), Mowzie's (4), BoMD (4), Aether + Deep Aether (4), Eternal Starlight (3), vanilla (3), Iron's Spells (2), Aquamirae (2), Deeper Darker (1), Friends & Foes (1). It also covers the 5 `block_factorys_bosses` bosses (#12). An Ascension "slay the roster" goal with a visible checklist. MIT. |
| 3 | `create-sky-village` | 0.0.38 (`W6ckOMnh`), release | 2026-04-28 | 140,591 | both | none in `mods.toml`; its structure NBT uses `create:` (9,344 palette refs) and `twilightforest:` (138) blocks, both in pack | **skyward** (overworld sky) | Two Create-built floating villages, `create_sky_village:skyvillage` (spacing 128) and `create_sky_village:highwind_village` (spacing 96), at absolute Y 150 to 250 in `#minecraft:is_overworld`. A brass-and-propeller town in the clouds is a strong tour stop. Caveats: chest loot tables include `minecraft:chests/end_city_treasure` and `bastion_treasure`, which is generous for the overworld (Lootr handles the chests); it shares altitude with Sky Whale Ship's Y 180 to 240. Licence ARR. |
| 4 | `create-schematic-compute` | 1.2.6.2 (`GpYwrARe`), release | 2026-10-24 | 231,043 | both | `create` `[6.0.10,)` (in pack, 6.0.10); neoforge `[21.1.233,)`; `sable` optional (in pack) | **programming** | A node-graph ("blueprint") visual programming computer for Create: `program_computer`, `blueprint`, `holographic monitor`, `radar` (3D holographic radar), `programmable_transmission`, `cnc_gearbox`, `kinetic_gauge`, `sensor` (attitude), `control_seat`, `portable_terminal`. Programming without Lua is a gentler on-ramp than CC: Tweaked, and the holographic radar and monitor are visual. MIT. |
| 5 | `create-rockets` | 0.5 (`v0x03Jys`), release | 2026-05-11 | 34,763 | both | `create` `[6.0.0,)`, `simulated` `[1.0.0,)` (provided by `create-aeronautics` 1.3.3) | **space-race** | Two two-block rocket engines for Simulated/Aeronautics contraptions, `create_rockets:raptor_3` and `create_rockets:saturn_v_f1`, fuelled through a thruster menu and throttled by redstone, with a damaging exhaust plume. Lets players build and fly a visible, physical rocket before Ad Astra's: a great screenshot and a Space Race opener on the Create side. Low downloads; MIT. |
| 6 | `create-flight-control` | 0.8.5 (`7EiOHIDJ`), release | 2026-11-20 | 214,197 | both | `create` `[6.0.10,)`, `geckolib` `[4.9.3,)` (pack 4.9.6), `sable` `[2.0.3,2.1.0)` (pack 2.0.6), all in pack | **skyward** (airships) | Flight computers for Aeronautics craft: `attitude_hold`, `altitude_hold`, `hud_projector`, `attitude_display`, `mouse_flight_controller`, `smart_vector_thruster_nozzle`, couplers and a `calculator` that records craft poses. Turns Aeronautics ships into flyable aircraft with a HUD. Caveats: 10 mixin configs into Sable/Aeronautics, and the `sable` range stops below 2.1.0, so a Sable 2.1 bump would break it. Pairs well with #5. Licence ARR. |
| 7 | `edf-remastered` | 5.0.2+mod (`5OYoqItD`), release | 2026-07-16 | 3,141,218 | server required, client optional | none (a datapack packaged as a mod) | **ascension** | A harder, still vanilla-feeling Ender Dragon: 31 functions in `data/endfight/function/` add attacks (`raining_fireballs`, `lightning_start`, `fangs`, `shulker`, `anvil`, `teleport`), a `miniboss` phase, dragon health scaling and crystal-respawn markers registered from live `end_crystal` entities (so it should follow YUNG's Better End Island's pillars). Gives Ascension's dragon kill some weight. Notes: its loot override sits at `data/minecraft/loot_tables/` (pre-1.21 path), so on 1.21.1 vanilla dragon loot stays; the tick function runs `@e[type=ender_dragon]` selectors every tick. GPL-3.0. Boot-test the End fight with YUNG's Better End Island and Nullscape. |
| 8 | `embers-floating-islands` | 1.5.3-1.21.1-neoforge (`NX2vCZkz`), release | 2026-08-28 | 37,260 | server only (client unsupported) | none (neoforge `[21.1.234,)`) | **skyward** (overworld sky) | 17 floating-island structures in two sets (`floating_islands:peaceful_islands`, `dungeon_islands`): amethyst, cherry shrine, cemetery, witch, pillager camp, steampunk, tower, paradise and nether islands. The NBT palettes use `waystones:` blocks (in pack) for `hut_with_waystone`, and loot is vanilla. Pure data, no client install. Licence ARR. |

### Alternates (also pass every rule)

| # | Slug | Version | Published | Downloads | Side | Required deps | Chapter | Why / caveat |
|---|---|---|---|---|---|---|---|---|
| 9 | `cbcperipheral` | 0.1.0 (`BQRcDDiT`), release | 2026-04-26 | 19,116 | server only | `computercraft` `[1.21.1-1.117.1,)` (pack 1.122.0), `createbigcannons` `[5.11.3,)` (pack 5.11.7), `create` | programming | CC: Tweaked peripherals for CBC cannon mounts and fixed cannon mounts (`CannonMountPeripheral`, `FixedCannonMountPeripheral`). Computer-aimed artillery is a good Programming capstone. **Same job as `cc-cbc`** 1.1.1 (`naLCoIB4`, 33,655 dl, Apache-2.0, cannon mount only): pick one. |
| 10 | `classicperipherals` | **pin 0.6.6** (`DBZz28vf`), release | 2026-11-03 | 28,537 | both | `computercraft` `[1.120.0,)`; neoforge `[21.1.228,)` | programming | 13 CC peripherals: radio tower (`tower_base`/`tower_segment`/`tower_head`), antenna, NFC reader + card, RFID scanner + badge, presence sensor, scanner, cryptographic accelerator. **The newest file, 0.6.7, requires neoforge `[21.1.266,)` and the pack is on 21.1.265, so it would refuse to load.** Pin 0.6.6 or bump the loader. Some overlap with Advanced Peripherals (player detector vs presence sensor). MIT. |
| 11 | `create-aeronautics-automated-logistics` | 0.7.0 (`ESwTkggq`), release | 2026-10-14 | 120,768 | both | `create` `[6.0.10,)`, `aeronautics_bundled` `[1.3.0,)` (pack 1.3.3) | skyward or brass-age | Airship and Simurail stations, vehicle transponders and a logistics terminal: record routes and run cargo airships on a schedule. MIT. Better after #6. |
| 12 | `bossesrise` | 2.1.2 (`lE9PF6Wp`), release | 2026-05-21 | 2,751,862 | both | `geckolib` `[4.8.2,5)` (pack 4.9.6) | dungeon-delving | Five souls-like boss lairs (`block_factorys_bosses:sandworm_nest`, `dragon_tower`, `underworld_arena`, `yeti_hideout`, `kraken_ship`) with the Infernal Dragon, Kraken, Sandworm, Yeti and Underworld Knight, and 13 advancements (`kill_all_bosses`, no-hit variants). Already covered by #2. Dungeon Delving isn't thin, and the kraken ship sits next to Seven Seas, so it's an alternate. Boot-test the arena distances. Licence ARR. |
| 13 | `grapplemod-skybound` | v1.1+1.21.1-neoforge (`ejlIzfJ8`), release | 2026-05-03 | 289,179 | both | `yet_another_config_lib_v3` `[3.0.0,)`: **provided by `fragmentum` 5.6.0 (in pack, YACL 3.6.6 jar-in-jar)** | skyward | Grappling hooks that attach to Create contraptions and Sable airships, plus Ender Staff, Porta-Rocket, Long Fall Boots and Wall-Running Boots. Fun traversal, but it relies on YACL arriving through Fragmentum; if Fragmentum drops it, this breaks. GPL-3.0. |

### Quest and `/locate` ids (from the jars)

| Slug | Structure ids for `locate.json` / FTB structure tasks | Item / advancement ids for quest tasks |
|---|---|---|
| `aerial-hell` | in `aerialhell:aerial_hell`: `aerialhell:mud_dungeon`, `lunatic_temple`, `shadow_catacombs`, `golden_nether_prison`, `shadow_pine_tower`, `stellar_stone_bricks_tower`, `upside_down_pyramid`, `floating_boat`, `copper_pine_cottage`, `lapis_robinia_hut`; overworld: `aerialhell:overworld_abandonned_portal`, `ground_abandonned_portal`, `cloud_abandonned_portal` | `aerialhell:stellar_portal_frame_ore`, `stellar_portal_frame_brick`, `stellar_lighter`, `aerial_hell_guide_book`. Advancements: `aerialhell:story/enter_aerial_hell`, `story/kill_mud_boss`, `story/kill_lunatic_boss`, `story/kill_lilith_boss`, `story/kill_golden_nether_boss` |
| `boss-checklist` | n/a | none. Use a checkmark task or the pack's existing boss kill tasks. |
| `create-sky-village` | `create_sky_village:skyvillage`, `create_sky_village:highwind_village` | none (no items). |
| `create-schematic-compute` | n/a | `create_schematic_compute:program_computer`, `blueprint`, `monitor`, `radar`, `cnc_gearbox`, `programmable_transmission`, `portable_terminal` |
| `create-rockets` | n/a | `create_rockets:raptor_3`, `create_rockets:saturn_v_f1` |
| `create-flight-control` | n/a | `create_flight_control:attitude_hold`, `altitude_hold`, `hud_projector`, `mouse_flight_controller`, `control_unit` |
| `edf-remastered` | n/a | none. Kill `minecraft:ender_dragon` (vanilla advancement `minecraft:end/kill_dragon`). |
| `embers-floating-islands` | `floating_islands:paradise_island`, `steampunk_island`, `tower_island`, `amethyst_island`, `hut_with_waystone`, `witch_island`, `pillager_camp` (17 in total) | none (no items). |

## Checked and rejected

| Slug | Data | Reason |
|---|---|---|
| `the-beyond` | 1.0.2 (`95uJ5nid`), release, 2026-12-06, 51,622 dl | A full End overhaul with its own `noise_settings` and 7 biomes. **Overlaps Nullscape** (in pack), which also reshapes End terrain. An add-on (`isleweaver`) exists only to reconcile End mods with it. A swap with Nullscape would be an owner call. |
| `enderscape` | 1.0.9, **beta**, 990k dl | Beta, needs `trimmed` and `yacl` as Modrinth deps, and a second End overhaul. |
| `dragonkind-evolved` | 1.5.3+mod, 2024-09-17 | Last NeoForge 1.21.1 file is from 2024. EDF Remastered (#7) covers the same idea. |
| `gliders` | 1.1.8+neoforge, release, 1.68M dl | jar `mods.toml` requires `commonnetworking` (new library). |
| `hang-glider` | v21.1.0, 2024-09-18 | Needs `puzzles-lib` (new library), and stale. |
| `mss-moogs-soaring-structures` | 2.3.0, release, 3.8M dl | Needs `moogs-structure-lib` (same reason as the other Moog's packs on 12-05). |
| `create-hostile-skies`, `creat-aeronautics-structures`, `create-radiologistics` | 0.3.0 / 1.1.0-Beta-3.1 / 1.1.4, all **beta** | Not release. `create-hostile-skies` (pillager airship raids) is a good watch-list item for Skyward. |
| `redstonepen` | 1.11.42, release, 372k dl | jar `mods.toml` declares minecraft `[1.21]` (exactly 1.21), which excludes 1.21.1. |
| `rftools-control` | 1.21-8.0.4, **beta** | Beta, and needs `rftools-base` and `mcjtylib`. |
| `integrated-*` (tunnels, terminals, crafting, scripting) | releases 2026-11-28 | Need `cyclops-core` and Integrated Dynamics (new library stack). |
| `turtle-charging-station` | 1.7.0, 2025-05-12 | Needs `telluriumforge` (new library). |
| `cc-terminals` | 0.1.1, release, 22.6k dl | Only two blocks (Terminal, Advanced Terminal), close to Tom's Peripherals' monitor/keyboard. |
| `ccliftlink` | 1.0.4, release | 2.8k downloads. |
| `ae-additions` | 6.0.2, release, 93k dl | 1024k to 65536k item, fluid and chemical cells **overlap MEGA Cells** and Applied Mekanistics. |
| `ae2-wcwt` | 1.4.1, release, 2026-12-06, 56k dl | A combined wireless terminal on top of ae2wtlib. It overlaps ae2wtlib's Universal Terminal, and one of its Modrinth optional deps points at a deleted project. |
| `ae2-toggleable-viewcell`, `rechiseled-ae2` | releases | Fine (deps in pack), but too small to fill Digital Storage. |
| `ae2-tangible-bookmarks` | 1.21.1-19.1.5 | Needs `myotus-lib` (new library). |
| `laser-bridges-and-doors` | 1.21.1-neoforge-6.3 | Needs `deimos` (new library). |
| `awesome-dungeon-the-end` | 3.1.1 | Needs `library-ferret` (new library). |
| `ohmymeteors` | 1.6.2, newest file 2026-12-08 | Still inside the 48 h window (as on 12-08). |
| `collectors-caravan` | 11.0.0, release, 36.6k dl, needs `geckolib` (in pack) | Fine (fossils, insects, meteorites), but it's a Homestead/Getting Started fit, not a thin chapter. Keep as an alternate. |
| `lost-sky-islands`, `shellbound-for-airship`, `create-grappling-hooks`, `delight-o-flight` | releases, 7k to 39k dl | Fine but small. Ember's Floating Islands (#8) and Create Sky Village (#3) cover sky structures better. |

## Sources
- `scripts/candidates.py` output, run on 2026-12-09. It queries `https://api.modrinth.com/v2/project/{slug}` and `https://api.modrinth.com/v2/project/{slug}/version?loaders=["neoforge"]&game_versions=["1.21.1"]`.
- Discovery: `https://api.modrinth.com/v2/search?query={term}&facets=[["categories:neoforge"],["versions:1.21.1"],["project_type:mod"]]` for the terms listed at the top.
- Aerial Hell: https://api.modrinth.com/v2/project/aerial-hell · version `wAC5NlY6` · jar `aerialhell-0.7.9_neoforge1.21.1.jar` (mods.toml, lang, `dimension/aerial_hell.json`, `neoforge/biome_modifier/overworld_stellar_portal_frame_ore.json`, `worldgen/structure/*.json`, `advancement/**/*.json`)
- Boss Checklist: https://api.modrinth.com/v2/project/boss-checklist · version `uLMcV8n5` · jar `boss_checklist-neoforge-5.4.0+1.21.1.jar` (mods.toml, `assets/boss_checklist/bosses.json`, `data/boss_checklist/server_bosses_ids.json`)
- Create: Sky Village: https://api.modrinth.com/v2/project/create-sky-village · version `W6ckOMnh` · jar `create_sky_village-0.0.38 NeoForge 1.21.1.jar` (mods.toml, `worldgen/structure/*.json`, `worldgen/structure_set/*.json`, `structure/*.nbt` palettes and loot tables)
- Create: Schematic Compute: https://api.modrinth.com/v2/project/create-schematic-compute · version `GpYwrARe` · jar `create-schematic-compute-1.2.6.2.jar` (mods.toml, lang)
- Create rockets: https://api.modrinth.com/v2/project/create-rockets · version `v0x03Jys` · jar `create_rockets-0.5.jar` (mods.toml, lang)
- Create: Flight Control: https://api.modrinth.com/v2/project/create-flight-control · version `7EiOHIDJ` · jar `create_flight_control-neoforge-0.8.5.jar` (mods.toml, lang, mixin configs)
- Ender Dragon Fight Remastered: https://api.modrinth.com/v2/project/edf-remastered · version `5OYoqItD` · jar `edf-remastered-5.0.2.jar` (mods.toml, `pack.mcmeta`, `data/endfight/function/*.mcfunction`, `data/minecraft/tags/function/tick.json`)
- Ember's Floating Islands: https://api.modrinth.com/v2/project/embers-floating-islands · version `NX2vCZkz` · jar `floating_islands-1.5.3-1.21.1-neoforge.jar` (mods.toml, `worldgen/structure*/*.json`, `structure/*.nbt` palettes and loot tables)
- Alternates: Modrinth project and version endpoints for `cbcperipheral` (`BQRcDDiT`), `cc-cbc` (`naLCoIB4`), `classicperipherals` (`Zz02h9XR` and `DBZz28vf`, both jars' mods.toml), `create-aeronautics-automated-logistics` (`ESwTkggq`), `bossesrise` (`lE9PF6Wp`), `grapplemod-skybound` (`ejlIzfJ8`); jar mods.toml and lang for each.
- Rejected-row data: Modrinth version endpoints and jars for `the-beyond` (`95uJ5nid`; `data/the_beyond/worldgen/`), `gliders` (`XMduptKZ`; mods.toml), `redstonepen` (`lpcV2XTc`; mods.toml), `ae-additions` (`gXxTjzyJ`; lang), `ae2-wcwt` (`DNMC0umU`; mods.toml, lang); `candidates.py` for the rest.
- Pack context: `packs/bones-ascension/pack.json` (chapter counts, loader 21.1.265), `packs/bones-ascension/modids.json` (dependency versions, `provides`, `incompatible`), `docs/ideas-2026-12-08.md`, `docs/research/2026-12-0{5,6,7,8}-candidates.md`, `docs/bones-ascension-progression.md`.

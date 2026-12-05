# Candidate mods, 2026-12-05

For: Bones Ascension 0.40.0 (NeoForge 1.21.1, loader 21.1.265, 243 mods). Research only: nothing here is in `pack.json` yet.

How the candidates were checked:
- `python3 scripts/candidates.py` (Modrinth) and `python3 scripts/candidates.py --cf` (CurseForge via cfwidget). These report the NeoForge 1.21.1 build, its release type and date, downloads, and any required dependencies missing from the pack.
- The Modrinth API v2 project and version endpoints, listed under Sources.
- The release jar of each recommended mod. I downloaded each one and read its `META-INF/neoforge.mods.toml`, `data/*/worldgen/structure/*.json` and `assets/*/lang/en_us.json`. Every structure id and item id below comes from those files.
- GitHub returned 403 through this session's proxy, so I couldn't browse the source repos. The repo URLs listed are the ones the Modrinth project records give.

Rules applied: a release build (not beta or alpha), newest file older than 48 hours (cutoff 2026-12-03), no library the pack doesn't already have, no overlap with a current mod, and a fit with a quest chapter. Every candidate was also checked against the "Checked, not added" lists in `docs/ideas-*.md`.

## Recommended

| # | Slug | Source | Version (NeoForge 1.21.1) | Date | Downloads | Deps (required) | Chapter | Why |
|---|---|---|---|---|---|---|---|---|
| 1 | `ct-overhaul-village` | Modrinth | 3.6.4 (`hJfyJvWt`), release | 2026-11-04 | 11,209,005 | `lithostitched` (already in pack) | getting-started | Biome-specific villages (beach, christmas, desert oasis, jungle tree, alpine mountain, mushroom, underground, plus fortified plains/mesa/swamp/taiga) and 11 pillager outpost variants. The first town a player finds stops looking vanilla. It adds to `#minecraft:village` and doesn't replace it. |
| 2 | `repurposed-structures-forge` | Modrinth | 7.5.22+1.21.1-neoforge (`8duZuWci`), release | 2026-08-20 | 5,593,918 | none | dungeon-delving | About 120 biome variants of vanilla structures: Jungle Fortress, Nether and End strongholds, Nether and Overworld cities, ocean and Nether ancient cities, 8 mansions, 18 mineshafts, nether temples, witch huts and villages. Good Explorer's Compass targets, and it ships a `pneumaticcraft:no_oil_lakes` tag for PneumaticCraft compat. |
| 3 | `when-dungeons-arise-seven-seas` | Modrinth | 1.0.4 (`erk04BGa`), release | 2025-10-24 | 4,070,965 | none (the jar requires only neoforge and minecraft) | dungeon-delving | Companion to `when-dungeons-arise`, which is already in the pack: five lootable ships at sea (Unicorn Galleon, Victory Frigate, Corsair Corvette, Pirate Junk, Small Yacht). It gives the ocean big, screenshot-friendly targets. Data-only jar (245 KB). |
| 4 | `born-in-chaos` | CurseForge, `cf_id` 686437 | born_in_chaos_[Neoforge]_1.21.1_1.7.6 (file 8268280), release | 2026-06-17 | 32,214,968 | none (geckolib and jei are optional) | dungeon-delving | A dark-fantasy mob set: Lord Pumpkinhead boss, Fallen Chaos Knight, Dire Hound Leader, Lifestealer and 30+ more. It adds 31 small structures (dark towers, clown caravans, observation towers, Mound of Hounds, graves) and a Dark Metal gear tier with a netherite upgrade. More mid-game combat between the YUNG dungeons and the Cataclysm bosses. |
| 5 | `nether-depths-upgrade` | Modrinth | 3.3 (`qkTeGOXY`), release | 2026-09-21 | 3,400,017 | `geckolib` (already in pack) | getting-started | Lava fishing: a Lava Fishing Rod, 10 Nether fish, Soul Sucker Boots, the Hell Strider enchant and Lava Vision potions, plus a fortress piece. It carries the Aquaculture fishing side path into the Nether. It needs NeoForge 21.1.248 or newer; the pack pins 21.1.265. |
| 6 | `packet-fixer` (QoL/perf) | Modrinth | 3.3.1 (`2C41Q8WX`), release | 2025-11-14 | 32,311,706 | none | core | Raises packet and NBT size limits and timeouts. That prevents the "Packet too big", "Tried to read NBT tag that was too big" and payload-size disconnects that large packs hit with full AE2 or Sophisticated inventories. The mod description says it is needed on both client and server (`side: both`), even though Modrinth tags it as optional on both. |

### Quest and `/locate` ids (from the jars)

| Slug | Structure ids for `locate.json` / FTB structure tasks | Item ids for quest tasks |
|---|---|---|
| `ct-overhaul-village` | tag `#ctov:village`; `ctov:large/village_plains_fortified`, `ctov:medium/village_mountain_alpine`, `ctov:large/village_desert_oasis`, `ctov:pillager_outpost_plains` | none (data-only, empty lang file) |
| `repurposed-structures-forge` | `repurposed_structures:fortress_jungle`, `repurposed_structures:stronghold_nether`, `repurposed_structures:city_nether`, `repurposed_structures:mansion_birch`, `repurposed_structures:ancient_city_ocean` | none (data-only) |
| `when-dungeons-arise-seven-seas` | `dungeons_arise_seven_seas:unicorn_galleon`, `dungeons_arise_seven_seas:victory_frigate`, `dungeons_arise_seven_seas:corsair_corvette`, `dungeons_arise_seven_seas:pirate_junk`, `dungeons_arise_seven_seas:small_yacht` | none (loot tables only) |
| `born-in-chaos` | `born_in_chaos_v1:dark_tower_forest`, `born_in_chaos_v1:clown_caravan_plains`, `born_in_chaos_v1:mound_of_hounds`, `born_in_chaos_v1:infernal_pumpkin` | `born_in_chaos_v1:dark_metal_ingot`, `born_in_chaos_v1:dark_metal_deposit`, `born_in_chaos_v1:lord_pumpkinheads_hat_helmet` (boss drop) |
| `nether-depths-upgrade` | `netherdepthsupgrade:nether_fortress_piece` | `netherdepthsupgrade:lava_fishing_rod`, `netherdepthsupgrade:obsidianfish`, `netherdepthsupgrade:soul_sucker_boots` |
| `packet-fixer` | n/a | n/a |

### Notes before adding
- **Villages stack up.** CTOV adds `#ctov:village` to `#minecraft:village`, and Repurposed Structures adds `#repurposed_structures:collections/villages` to it too. Both tags have `"replace": false`. With Ribbits, villages could get dense. Look at a seeded world, and if needed thin out RS villages with a structure_set override in the Paxi `bones-worldgen` datapack.
- **RS strongholds:** RS adds its Nether and End strongholds to `#minecraft:eye_of_ender_located` (`"replace": false`). Eyes of Ender thrown in the Overworld still find the YUNG Overworld stronghold, so the End route doesn't change. Run the boot test's locate pass anyway.
- **RS and YUNG mineshafts:** RS adds new biome-variant mineshaft structures alongside the vanilla mineshaft that YUNG's reworks. Both kinds can generate, which is expected.
- **Born in Chaos** adds new hostile spawns and a "Something powerful is invading this world..." mini-boss event. It tips the overworld toward harder combat, so a boot plus a short night test is worth doing. It doesn't need geckolib, but the pack has it anyway.
- **Load order:** every recommended jar declares `neoforge` `[21.1.x,)` ranges that 21.1.265 satisfies. The highest is Nether Depths Upgrade at 21.1.248.

## Checked and rejected

| Slug | Result | Reason |
|---|---|---|
| `galosphere` | 1.21.1-1.5.5, release, 2026-06-13, 7.3M dl, no deps | Cave biomes (allurite/lumiere/pink salt) next to Terralith's own cave generation, the same concern that held back `yungs-better-caves` on 12-02. It also adds a silver/palladium ore line that Almost Unified would need to handle. Worth a dedicated underground world check before adding. |
| `integrated-villages` | 1.4.0, release, 2026-11-25, 894k dl | Overlaps CTOV, and one village overhaul is enough. CTOV has 12x the downloads and a public source repo. |
| `tidal-towns` | 2.0+mod, release, 2026-09-20, 4.2M dl | Floating villages. Fine, but it piles onto CTOV, RS `village_ocean` and Seven Seas. Hold as an alternate. |
| `better-archeology` | 1.21.1-1.3.9, release, 2026-10-08, 7.7M dl; needs architectury-api and resourceful-config (both in pack) | A good alternate for Dungeon Delving or Getting Started. Held only to keep the batch at six and to avoid a fourth structure mod in one run. |
| `mobs-of-mythology` | 3.1.0, release, 2026-11-15, 3.2M dl; needs smartbrainlib, architectury-api, azurelib (all in pack) | A good alternate. Born in Chaos fills the "new mob set" slot today. |
| `kobolds` | 4.0.3, release, 2026-12-01, 660k dl | Outside the 48-hour window, but downloads are low. Keep as an alternate. |
| `ecologics` | 2.3.12, release, 2026-11-25, 6.1M dl | Overworld-life additions next to Friends & Foes. Same reasoning as the `naturalist` rejection on 11-29 and 12-04. |
| `sparsestructures` | 3.0, release, 2025-04-23 | Spreading structures out pushes boss arenas against the boot test's `_max_distance: 8000` in `locate.json`. It works against the Paxi boss-spacing datapack. |
| `moogs-voyager-structures`, `mes-moogs-end-structures`, `mns-moogs-nether-structures` | release builds | All need `moogs-structure-lib`, a new library. |
| `trek` | B0.6.2, beta | Beta. |
| `fast-item-frames`, `leaves-be-gone`, `pick-up-notifier` | release builds | Each needs `puzzles-lib` (new library; same reason as `mutant-monsters` on 12-01). |
| `alternate-current`, `ai-improvements` | release builds | Last NeoForge builds date from 2024 (2024-08-26 and 2024-06-14). |
| `creeper-overhaul`, `philips-ruins`, `hopo-better-ruined-portals` | release builds, 2025-01-04 / 2025-01-06 / 2025-04-13 | Fine but stale and small. `hopo-better-mineshaft` overlaps `yungs-better-mineshafts`. |
| `the-graveyard`, `the-outer-end`, `spawn`, `sullysmod` | Modrinth | 0 NeoForge 1.21.1 builds. |
| `let-me-despawn`, `more-culling`, `the-knights-of-the-pickled-fall`, `shrines-structures`, `dungeon-crawl` | Modrinth | Not on Modrinth under these slugs. Not followed up. |

Not re-proposed (already rejected or awaiting an owner decision): the-undergarden, incendium, relics-mod, naturalist, chipped, storage-drawers, corail-tombstone, enchantment-descriptions, hexerei, expanded-delight, regions-unexplored, natures-spirit, yungs-better-caves, idas, towns-and-towers, mutant-monsters, Apotheosis, Oritech, MineColonies, Distant Horizons.

## Sources
- `scripts/candidates.py` output, run on 2026-12-05. It queries `https://api.modrinth.com/v2/project/{slug}/version?loaders=["neoforge"]&game_versions=["1.21.1"]` and `https://api.cfwidget.com/minecraft/mc-mods/{slug}`.
- CTOV: https://api.modrinth.com/v2/project/ct-overhaul-village · https://api.modrinth.com/v2/version/hJfyJvWt · jar `[neoforge]ctov-1.21.1-3.6.4.jar` (https://cdn.modrinth.com/data/fgmhI8kH/versions/hJfyJvWt/) · source https://github.com/ChoiceTheorem/ChoiceTheorem-s-overhauled-village
- Repurposed Structures: https://api.modrinth.com/v2/project/repurposed-structures-forge · https://api.modrinth.com/v2/version/8duZuWci · jar `repurposed_structures-7.5.22+1.21.1-neoforge.jar` (https://cdn.modrinth.com/data/QDNS5oAT/versions/8duZuWci/) · slug found via https://api.modrinth.com/v2/search?query=repurposed%20structures (the slug `repurposed-structures` doesn't exist)
- When Dungeons Arise: Seven Seas: https://api.modrinth.com/v2/project/when-dungeons-arise-seven-seas · https://api.modrinth.com/v2/version/erk04BGa · jar `DungeonsAriseSevenSeas-1.21.x-1.0.4-neoforge.jar`
- Born in Chaos: https://www.curseforge.com/minecraft/mc-mods/born-in-chaos · https://api.cfwidget.com/minecraft/mc-mods/born-in-chaos · jar https://edge.forgecdn.net/files/8268/280/born_in_chaos_%5BNeoforge%5D_1.21.1_1.7.6.jar (mods.toml: geckolib and jei optional)
- Nether Depths Upgrade: https://api.modrinth.com/v2/project/nether-depths-upgrade · https://api.modrinth.com/v2/version/qkTeGOXY · jar `netherdepthsupgrade-3.3-1.21.1-NeoForge.jar` · source https://github.com/Scouter456/Nether_Depths_Upgrade
- Packet Fixer: https://api.modrinth.com/v2/project/packet-fixer (body: "required in Client and Server sides") · https://api.modrinth.com/v2/version/2C41Q8WX · source https://github.com/TonimatasDEV/PacketFixer
- Dependency id lookup: https://api.modrinth.com/v2/projects?ids=["XaDC71GB","8BmcQJ2H","lhGA9TYQ","M1953qlQ","PuyPazRT","7zlUOZvb"] (lithostitched, geckolib, architectury-api, resourceful-config, smartbrainlib, azurelib)
- Rejected-row data: `https://api.modrinth.com/v2/project/{galosphere,integrated-villages,tidal-towns,better-archeology,mobs-of-mythology,kobolds,ecologics}` and the `candidates.py` output for the rest.
- Pack context: `packs/bones-ascension/pack.json`, `packs/bones-ascension/locate.json`, `docs/mission.md`, `docs/bones-ascension-progression.md`, `docs/ideas-2026-11-2*.md`, `docs/ideas-2026-11-30.md`, `docs/ideas-2026-12-0*.md`.

# Candidate mods, 2026-12-08

For: Bones Ascension 0.43.0 (NeoForge 1.21.1, loader 21.1.265, 257 mods). Research only: nothing here is in `pack.json` yet.

How the candidates were checked:
- `python3 scripts/candidates.py` (Modrinth, and `--cf` for CurseForge). It reports the NeoForge 1.21.1 build, its release type and date, downloads, and any required dependencies missing from the pack. Every release type and date below was also read from `/v2/project/{slug}/version?loaders=["neoforge"]&game_versions=["1.21.1"]`. The newest NeoForge 1.21.1 file of every recommended mod is a release from before the 2026-12-06 cutoff.
- The Modrinth API v2 search and project endpoints (listed under Sources). Candidates came from searching `categories:neoforge` + `versions:1.21.1` sorted by downloads for "ad astra", "astra", "space", "planet", "rocket", "galaxy", "moon", "oxygen", "satellite", "stellar", "astronaut", "cosmic", "orbit", "asteroid", "solar panel", "meteor", "telescope", "stars", "aurora", "sky", "nebula", "jetpack", "applied energistics", "energistics", "ae2", "ae2 addon", "storage", "refined storage", "mekanism", "mekanism addon" and "fusion". A web search of CurseForge for Ad Astra add-ons found one CurseForge-only project (`ad-astra-planets`).
- The release jar of each recommended mod, downloaded to `/tmp/claude-0/research-jars/2026-12-08/jars/`. Jars I read but don't recommend are in `jars/` and `checked/`, and pack jars I fetched for comparison (Paxi, Mekanism, Evolved Mekanism, ExtendedAE, ae2wtlib) are in `pack-ref/`. For each jar I read `META-INF/neoforge.mods.toml`, lang files, every recipe JSON (each shaped pattern checked for equal row widths), worldgen JSON, tags and mixin configs. For Sky Whale Ship I also parsed all 27 structure `.nbt` files. For Mekanism Curios and Exposure: Space I checked that every mixin target class exists in the pack's Mekanism 10.7.19.85 jar and in Exposure 1.9.21.
- `packs/bones-ascension/modids.json` was scanned for `incompatible` entries that name any new mod id, and for jars that already provide one. None do, and none of the new jars declares an incompatibility.

Rules applied: a release build (not beta or alpha), newest file older than 48 hours (cutoff 2026-12-06), no library the pack doesn't already have, no overlap with a current mod, and a fit with a quest chapter. Every candidate was checked against the "Checked, not added" lists in `docs/ideas-*.md` and the "Checked and rejected" tables in `docs/research/`. `mekanism_extra` is new (the older `mekanism-extras` slug had no 1.21.1 build). None of the recommended slugs has been proposed before.

**The Space Race add-on pool is almost exhausted on Modrinth.** Of the 13 Modrinth hits for "ad astra", the pack has 3. `ad-astra-more-structures` was rejected on 12-07. The rest have under 20k downloads, need Stellaris, or need a library the pack doesn't have (see Checked and rejected). So Space Race gets an observatory branch (sky and astrophotography) instead of more Ad Astra content. The one substantial Ad Astra add-on (`ad-astra-planets`) is on the watch list.

## Recommended

| # | Slug | Source | Version (NeoForge 1.21.1) | Date | Downloads | Deps (required) | Chapter | Why |
|---|---|---|---|---|---|---|---|---|
| 1 | `stellarview` | Modrinth | 0.5.3 (`g6rSPP7e`), release | 2026-08-25 | 259,051 | none (neoforge `[21.1.0,)`, minecraft `[1.21.1, 1.22)`) | space-race (visual) | It replaces the night sky with a 3D galaxy: the Milky Way, Andromeda, Triangulum and other galaxies, dust clouds, real star colours and meteor showers. Its jar ships view centres for `minecraft:overworld`, `minecraft:the_end`, `aether:the_aether` and `twilightforest:twilight_forest`, and all four dimensions are in the pack. That makes a strong "look up" stop for a Space Race opener and for the tour. It's client-only (Modrinth `server_side: unsupported`; mods.toml neoforge dep `side="CLIENT"`) and has no items. Source: Povstalec/StellarView. |
| 2 | `exposure` | Modrinth | 1.9.21 (`tjX0GpFW`), release | 2026-11-09 | 15,259,786 | none (`create` optional `[6.0.7,)`, pack has 6.0.10) | space-race (with #3); also a fun photo pick | A film camera mod: take photos with `exposure:camera`, develop the film in a `exposure:lightroom` and hang prints in `exposure:photograph_frame`. It's the base for #3, and in-game photos suit a pack that already tours itself with screenshots. MIT, source mortuusars/Exposure. |
| 3 | `exposure-space` | Modrinth | 1.5.0 (`XZ2VmwVn`), release | 2026-11-28 | 37,614 | `exposure` (#2), `architectury` (in pack; jar wants `[13.0.8,)`) | space-race | Astrophotography: 455 real cosmic objects (`data/exposure_space/cosmic_object/*.json`) are captured at night through a `space_filter` and a telescopic lens (tiers normal → good → excellent → sculk), then studied in an FE-powered **Photo Analyzer** (lang: "Energy: %s / %s FE", so Powah or Mekanism power ties in). There are three sky events (`aurora_storm`, `meteor_shower`, `deep_sky_night`), a `night_analyzer` forecast block and a `cosmic_album`. It has 8 advancements (`exposure_space:first_object`, `halfway_catalog`, `all_objects` …) that suit FTB advancement tasks, so it gives Space Race a ladder you can climb before your first rocket. All 8 recipes use vanilla items or `exposure:lightroom`. |
| 4 | `applied-create` | Modrinth | 1.1.8 (`rqrW3P8C`), release | 2026-10-24 | 93,492 | `create` (6.0.10; jar wants `[6.0,)`), `ae2` (19.2.20; `[19.0,)`), `kotlinforforge` (5.13.0; `[5,)`), all in pack | digital-storage | AE2 ↔ Create in a way the pack doesn't have yet. **Andesite/Brass Pattern Providers** push AE2 patterns into a Mechanical Crafter grid, a **Stress P2P Tunnel** sends rotation through ME, the **ME Gearbox** and **Kinetic Energy Acceptor** convert stress to and from ME, and **Stress Storage Cells** (1k–256M) store stress. Create Stock Bridge (in pack) only links Create's stock network to AE2 inventories, so they don't overlap. Its `extendedae:crystal_assembler` / `circuit_cutter` recipes have a `neoforge:mod_loaded extendedae` condition, and ExtendedAE is in the pack. |
| 5 | `mekanism-curios` | Modrinth | 1.2.1 (`SCc0MUEv`), release | 2025-05-31 | 90,492 | `mekanism` (10.7.19.85; jar wants `[10,)`), `curios` (9.6.1; `[9,)`), both in pack | mekanism (QIO) | It adds two Curios slots (`qio`, `teleporter`) for `mekanism:portable_qio_dashboard` and `mekanism:portable_teleporter`, with keybinds to open the QIO grid and to quick-teleport. QIO is Mekanism's digital storage, so this ties the two chapters together. It's a good reward step after "Portable QIO". MIT, source TonimatasDEV/MekanismCurios. |
| 6 | `sky-whale-ship` | Modrinth | 1.0.3 (`a6Zub3tW`), release | 2025-11-02 | 810,255 | none | dungeon-delving (exploration / visual) | Four kinds of giant whales flying at Y 180–240 over the overworld: a whale town, a whale ship, a lighthouse whale and an arena whale, plus a frozen whale over taiga. It's pure data (jigsaw structures, vanilla blocks and vanilla loot tables), so Lootr handles its chests. It's a top screenshot stop, and the arena whale (an evoker and an illusioner) is a mid-game fight. |

Seven mod jars were checked in depth and not recommended. The closest misses are `me-beam-former` (overlaps ExtendedAE's Wireless Connector), `mekanism_extra` (overlaps Evolved Mekanism) and `ae2-import-export-card` (overlaps ae2wtlib's Magnet Card and Restock). See Checked and rejected.

### Quest and `/locate` ids (from the jars)

| Slug | Structure ids for `locate.json` / FTB structure tasks | Item / advancement ids for quest tasks |
|---|---|---|
| `stellarview` | n/a | none (client sky only). Use a checkmark task, for example "Look up on a clear night". |
| `exposure` | n/a | `exposure:camera`, `exposure:black_and_white_film`, `exposure:color_film`, `exposure:lightroom`, `exposure:photograph`, `exposure:album`, `exposure:photograph_frame` |
| `exposure-space` | n/a | `exposure_space:space_filter`, `exposure_space:normal_telescopic_lens`, `good_telescopic_lens`, `excellent_telescopic_lens`, `sculk_telescopic_lens`, `exposure_space:analyzer` (Photo Analyzer), `exposure_space:night_analyzer`, `exposure_space:cosmic_album`. Advancements: `exposure_space:root`, `first_object`, `event_photographer`, `event_exclusive`, `halfway_catalog`, `all_objects`, `sculk_lens`, `traded_photo`. |
| `applied-create` | n/a | `appliedcreate:andesite_pattern_provider`, `appliedcreate:brass_pattern_provider` (and `_part` variants), `appliedcreate:brass_pattern_provider_upgrade`, `appliedcreate:me_gearbox`, `appliedcreate:kinetic_energy_acceptor`, `appliedcreate:stress_storage_cell_1k` … `_256m`, `appliedcreate:stress_processor`, `appliedcreate:advanced_stress_processor`. The Stress P2P Tunnel (`appliedcreate:stress_p2p_tunnel`) comes from attuning a P2P with a shaft, cogwheel or gearbox (tag `appliedcreate:p2p_attunements/stress_p2p_tunnel`), not from a crafting recipe. |
| `mekanism-curios` | n/a | No items of its own. Quest on `mekanism:portable_qio_dashboard` and `mekanism:portable_teleporter`. |
| `sky-whale-ship` | under `minecraft:overworld`: `sky_whale_ship:whale`, `sky_whale_ship:whaleship`, `sky_whale_ship:whalelight`, `sky_whale_ship:whalearena` (biome `#minecraft:is_overworld`). `sky_whale_ship:frozen_whale` is `#minecraft:is_taiga` only, so leave it out of `locate.json`. Spacing/separation (chunks): whale 190/35, whaleship 178/35, whalelight 171/35, whalearena 183/35, frozen_whale 220/40. | none of its own. Chests use `minecraft:chests/simple_dungeon`, `stronghold_library`, `abandoned_mineshaft`, `underwater_ruin_big` and `ancient_city`. |

### Notes before adding
- **Stellar View and shaders.** The pack ships Iris and Sodium. Stellar View has a "[Shader compat] Static Sky" option (`gui.stellarview.static_sky`). With a shader pack on, the shader may draw its own sky, so take the tour screenshot with shaders off. Ad Astra's planet skies aren't touched: the jar has no `ad_astra` view centre, and the add-on that adds them (`adastra-stellarview-compatibility`) also needs `stellar-view-mixin-renderer` and has 2k downloads. Ship Stellar View as `side: client`. License: Modrinth says CC-BY-NC-SA-4.0 and the jar's mods.toml says MIT. Either is fine for a modpack.
- **Exposure: Space draws its own sky layer too.** Its client config has an option (`text.autoconfig.exposure_space.option.stellarView`) that keeps studied objects visible in the night sky. That's its own renderer (`com/exploredspace/client/render/CosmicSkyRenderer`), not a hook into the Stellar View mod, so check both together in one client night shot. Capture only works at night (`ViewfinderState` checks day time 13000–23000). It has 5 mixins (`defaultRequire: 1`) into Exposure classes, and all 5 targets exist in Exposure 1.9.21. Keep `exposure` and `exposure-space` on the same update. Risk: 37k downloads, no source repo, and 11 builds between 2026-06-21 and 2026-11-28. It has the lowest download count I'd recommend, so give it one boot and one client night shot before it goes in.
- **Applied Create is ARR with no public source.** `creative_stress_cell` ↔ `create:creative_motor` are 1:1 shapeless conversions, so they don't create anything from nothing. The jar has an `appliedcreate:me_blueprint_cannon` and an `appliedcreate:spatial_assembler` but no recipe for either, so don't quest them. Its `mineable/pickaxe` tag sits in the pre-1.21 folder `data/minecraft/tags/blocks/` (plural), which 1.21.1 ignores, so the pattern providers may mine slowly with a pickaxe. That's cosmetic. Stress cells store rotation inside ME, which could make Create power easier to carry around. That's fine for Digital Storage, which comes after Brass Age.
- **Mekanism Curios mixes into Mekanism.** It has 11 mixins with `defaultRequire: 1`, and it was built in 2025-05, before Mekanism 10.7.19. Every target class exists in the pack's `Mekanism-1.21.1-10.7.19.85.jar` (`ContainerTypeRegistryObject`, `ItemSecurityUtils.claimOrOpenGui`, `MekanismItemContainer.addInventorySlots/stillValid`, `MekanismItemContainerType`, `PacketUtils.enumCodec`, `PortableQIODashboardContainer`, and the `PacketItemButtonPress`, `PacketItemGuiInteract`, `PacketPortableTeleporterTeleport` and `PacketSetItemFrequency` packets). A failed injection would still crash on load, so a boot is the real test. A future Mekanism update is the main risk.
- **Sky Whale Ship.** Its templates are DataVersion 3465 (1.20.1), so the DataFixer upgrades them on load, and every block is `minecraft:`. Three whale-ship variants hold 2 spawners each (they place 4 phantoms and 4 skeletons in the template), and the arena whale places an evoker, which drops a Totem of Undying. The project page says ARR and the jar says MIT. With spacing of 171–220 chunks, each type is rare. Add the four ids to `locate.json` and run `scripts/boot_test.py` against the 8000-block `_max_distance`. If a type fails on the pinned seed, keep only `whale` and `whaleship`. The `StructurePlacer` class is an unused helper. Worldgen is all data.
- **Load order and versions:** every new jar's `neoforge` range is satisfied by 21.1.265. The highest are Exposure: Space `[21.1,)` and ae2 `[19.0,)` for Applied Create. No new library is needed. `kotlinforforge`, `architectury`, `curios` and `create` are all already in `modids.json`.

## Nyctophobia fix

Background: `nyctophobia` 2.0.1+mc1.21.1 (`NUshrhit`, release 2026-11-22) was held on 12-07 because two of its biomes spawn wither skeletons on the overworld surface.

**Files** (in `nyctophobia-neoforge-mc1.21.1-2.0.1.jar`; originals copied to `/tmp/claude-0/research-jars/2026-12-08/nyctophobia-biomes/`, and patched copies with only that one type changed to `minecraft:stray` are in `/tmp/claude-0/research-jars/2026-12-08/nyctophobia-biomes/patched/`):
- `data/nyctophobia/worldgen/biome/eroded_haunted_forest.json`
- `data/nyctophobia/worldgen/biome/burnt_forest.json`

No other file in the jar mentions `wither_skeleton`, and the jar has no biome modifiers.

**Full `spawners.monster` lists:**

`eroded_haunted_forest.json`:
```json
"monster": [
  { "type": "minecraft:wither_skeleton", "maxCount": 3, "minCount": 2, "weight": 8 },
  { "type": "minecraft:skeleton",        "maxCount": 2, "minCount": 1, "weight": 8 }
]
```
The other categories are `creature`: bat (weight 10, 1–1) and cat (1, 1–1). `ambient`, `axolotls`, `misc`, `underground_water_creature`, `water_ambient` and `water_creature` are empty, and `spawn_costs` is `{}`.

`burnt_forest.json`:
```json
"monster": [
  { "type": "minecraft:skeleton",         "maxCount": 4, "minCount": 2, "weight": 10 },
  { "type": "minecraft:wither_skeleton",  "maxCount": 2, "minCount": 1, "weight": 5 },
  { "type": "minecraft:silverfish",       "maxCount": 2, "minCount": 1, "weight": 4 },
  { "type": "minecraft:spider",           "maxCount": 4, "minCount": 4, "weight": 100 },
  { "type": "minecraft:zombie",           "maxCount": 4, "minCount": 4, "weight": 95 },
  { "type": "minecraft:zombie_villager",  "maxCount": 1, "minCount": 1, "weight": 5 },
  { "type": "minecraft:skeleton",         "maxCount": 4, "minCount": 4, "weight": 100 },
  { "type": "minecraft:creeper",          "maxCount": 4, "minCount": 4, "weight": 100 },
  { "type": "minecraft:slime",            "maxCount": 4, "minCount": 4, "weight": 100 },
  { "type": "minecraft:enderman",         "maxCount": 4, "minCount": 1, "weight": 10 },
  { "type": "minecraft:witch",            "maxCount": 1, "minCount": 1, "weight": 5 }
]
```
The other categories are `ambient`: bat (10, 8–8), `creature`: bat (10, 1–2) and `underground_water_creature`: glow_squid (10, 4–6). The rest are empty, and `spawn_costs` is `{}`.

**Verdict: yes, a same-path override in the Paxi pack works.** Copy each patched file to `overrides/config/paxi/datapacks/bones-worldgen/data/nyctophobia/worldgen/biome/<name>.json`. That's the pack's existing Paxi datapack, and its `pack.mcmeta` is `pack_format` 48, the same as Nyctophobia's. Why it works:
1. **The JSON is what loads.** Nyctophobia's Java biome builders (`com/lion/nyctophobia/world/biomes/*`, `data/NDataGen`, `data/NDynamicRegistryProvider`) are used only by Fabric datagen (`NDataGen implements net.fabricmc.fabric.api.datagen.v1.DataGeneratorEntrypoint`). At runtime `Nyctophobia.init` calls only `NBiomes.init` (registers the keys), the TerraBlender region and the surface rules. So the biome contents come from `data/nyctophobia/worldgen/biome/*.json` in the datapack registry, and a higher pack replaces them.
2. **Paxi packs sit above mod data.** `PaxiRepositorySource` builds each pack with `new PackSelectionConfig(true, Pack.Position.TOP, false)` (required, top, not fixed). `MixinPackRepositoryNeoForge.paxi_buildEnabledProfilesNeoForge` injects at `RETURN` of `PackRepository.rebuildSelected` and inserts the Paxi packs with `Pack.getDefaultPosition().insert(...)`, so they land after NeoForge's mod data pack. For a dynamic-registry entry such as a biome, the highest pack's file at the same path wins whole, with no merging.
3. **It already works in this pack.** `bones-worldgen` overrides `data/cataclysm/worldgen/structure_set/*.json` the same way, and the 11-25 boot test measured the shorter arena distances (`docs/ideas-2026-11-25.md`). The server log shows `Found new data pack bones-worldgen, loading it automatically`.

Caveats:
- The override has to be the **full** biome file (it replaces, it doesn't merge). The patched copies are complete, with only the `type` string changed. If Nyctophobia later changes these biomes, the override silently keeps the old 2.0.1 features. Re-diff on every Nyctophobia update.
- Natural spawning reads the biome's spawn settings live, so the fix also applies to chunks that were already generated. Nothing is stored in the chunk.
- Strays spawn more rarely than the skeletons they replace. `Stray.checkStraySpawnRules` (1.21.1) calls `checkMonsterSpawnRules` and then requires `canSeeSky(pos)` unless the spawn comes from a spawner. Under Haunted Forest canopy, fewer will spawn. That's fine for the goal (no surface wither skulls).
- **A more update-proof alternative** is a NeoForge biome modifier in the same Paxi pack, for example `data/bones/neoforge/biome_modifier/nyctophobia_no_wither_skeletons.json` with `{"type":"neoforge:remove_spawns","biomes":["nyctophobia:eroded_haunted_forest","nyctophobia:burnt_forest"],"entities":"minecraft:wither_skeleton"}`, plus a `neoforge:add_spawns` file for `minecraft:stray` if you want the replacement. Both types are in NeoForge 21.1.265 (`BiomeModifiers$RemoveSpawnsBiomeModifier(HolderSet<Biome>, HolderSet<EntityType<?>>)` and `$AddSpawnsBiomeModifier`). This doesn't copy Nyctophobia's biome files, so it survives updates. Also, NeoForge runs the REMOVE phase after the ADD phase, so a wither_skeleton spawn added by another mod to those biomes is stripped too. Either way, after adding, grep the boot log for `nyctophobia` parse errors and check `/locate biome nyctophobia:burnt_forest` on a test world.

## Checked and rejected

| Slug | Result | Reason |
|---|---|---|
| `ad-astra-planets` (CurseForge only; files 9581943 / 9323739) | `adastraplanets-1.21.1-1.0.1.jar`, release, 2026-11-12, ~6.7k downloads | **Watch list.** This is the add-on Space Race needs: rocket tiers 5–10, every outer planet and moon, 23 metals, an Environmental Liner (Curios), and seven landmark structures (`adastraplanets:<world>/<name>`). It has optional Create, Mekanism, IE, Industrial Foregoing, Mystical Agriculture, Productive Bees, Pneumaticcraft and AE2 recipes, all of which are in the pack. Its mods.toml wants `ad_astra [1.16.26,)` (pack has exactly 1.16.26), `geckolib [4.9.3,)` (pack 4.9.6) and neoforge `[21.1.264,)`. Held because it's 4 weeks old, has very few downloads, and cfwidget hasn't indexed it yet (`candidates.py --cf` can't lock it). It would also double Space Race's size in one step, which deserves its own day and boot. Source: github.com/duduslugee/ad-astra-planets. |
| `me-beam-former` | 1.21.1-1.3.0, release, 2026-03-16, 133k dl | **Overlaps ExtendedAE** (in pack): `extendedae:wireless_connect` "ME Wireless Connector" + `wireless_tool` already link two ME networks without cables. The beam former does the same, but with a visible beam (16×16×32 range) and an Omni variant, plus a `wireless_energy_tower` for wireless power to machines. Recipes are valid (all 5 checked). It's a good **screenshot alternate** if the owner wants the beam visuals anyway. |
| `ae2-import-export-card` | 1.21.1-1.9.1, release, 337k dl | **Overlaps ae2wtlib** (in pack): ae2wtlib already has a Magnet Card ("Pickup to ME") and Restock (`gui.ae2wtlib.restock`), which cover most of the Import and Export cards. |
| `aeinfinitybooster` | 2.1.2, release, 236k dl | Infinite-range and dimension cards overlap ae2wtlib's Quantum Bridge Card for wireless terminals. |
| `ae2-omni-cells` | 1.1.6, release, 130k dl | Its 1k–256M "OMNI" cells overlap MEGA Cells (in pack) at 1M–256M. |
| `bigger-ae2` | 21.2.3, release | Bigger cells also overlap MEGA. |
| `extendedae-plus` | 1.6.4.2, release, 265k dl | A large grab-bag of ExtendedAE QoL changes (optional `neoecoae`, `ftbteams`). Not enough single-feature value for a quest. Alternate. |
| `ae2-crystal-science`, `ae2-lightning-tech`, `neoecoae`, `applied-experienced` | beta / newest 2026-12-08 + needs `thunderbolt-core` / newest 2026-12-08 + needs `ldlib` / needs `experiencelib` | Not release, inside the 48 h window, or a new library. |
| `mekanism_extra` (Mekanism Extras) | 1.21.1-1.4.2, release, 2026-11-06, 258k dl | **Overlaps Evolved Mekanism** (in pack). Extras adds Absolute/Supreme/Cosmic/Infinite factories, cables, energy cubes, induction cells and bins. Evolved Mekanism already adds Overclocked/Quantum/Dense/Multiversal/Creative tiers of the same blocks (its lang has 665 block/item names, including "Dense Smelting Factory", "Dense Energy Cube" and "Multiversal Bin"). Two tier ladders on top of each other would be confusing. Its Naquadah reactor is the only new idea. |
| `mekanismmoremodules` (MoreMekasuitModules) | 1.2-release, 119k dl | Mostly TaCZ gun modules (recipes `quick_aiming`, `quick_reloading`, `recoil_offset`, `tacz-redundancy/`, `thirst/`). TaCZ isn't in the pack. |
| `mekanism-covers` | 1.3-BETA | Beta. |
| `kubejs-mekanism` | 2101.1.7-build.18 | Beta. |
| `more-mekanism-processing` | 6.4, 2025-03-14, 53k dl | Old, and few downloads. |
| `mekanistic-routers` | 1.1.1 | Needs `modular-routers` (rejected before). |
| `better-fusion-reactor-for-mekanism` | 1.5.9rc1 | Its version string is a release candidate. It's a balance change, so an owner call. |
| `caelum` | 3.0.0.7, release, 317k dl | Also replaces the overworld sky (Keplerian planets, eclipses). Pick one sky mod. Stellar View covers 4 of the pack's dimensions, Caelum only the overworld. |
| `northstar-redux`, `create-cosmonatics` | 0.6.6 beta / 26.08.307 beta | Not release. Both are also second space mods next to Ad Astra. |
| `creating-space` | 1.7.23, release, 81k dl | A second space mod (its own rockets and planets) next to Ad Astra. |
| `stellaris`, `per-spatium`, `create-stellaris` | n/a | Stellaris is a different space mod. Not re-proposed (12-07). |
| `cosmonautics-deep-air` | 1.0.2 | Needs `create-deep-seas`. |
| `simple-structure-ad-astra`, `dungeon-and-village-ad-astra`, `ad-astra-recycling`, `ad-astra-asteroid-belt`, `ad-astra-orbit` | releases with 16k / 18k / 6k / 2k / 1k dl (`ad-astra-orbit` has 6.7k on CurseForge) | Too few downloads, the same bar as 12-07. `dungeon-and-village-ad-astra` was already rejected on 12-07. |
| `adastra-stellarview-compatibility` | 1.2.0, 2k dl | Needs `stellar-view-mixin-renderer` (a new library) and has very few downloads. Revisit if it grows. |
| `enhanced-celestials` | 6.0.2.6, release, 2.58M dl | Needs `corgilib` and `data-anchor` (new libraries). |
| `smooth-skies` | 2.10.4 | Needs `yacl`. |
| `iron-jetpacks` | 8.0.12, newest file 2026-12-08 | Inside the 48 h window, and it overlaps Create Jetpack (in pack). |
| `ohmymeteors` | 1.6.2, newest file 2026-12-08, 47k dl | Inside the 48 h window. A possible alternate for meteorite craters later. |
| `celestia-sky` | 1.2.4, 17k dl | Too few downloads. |
| `solar-flux-reborn` | 21.1.8 | Needs `hammer-lib` (a new library). |
| `stellarity-lite` | 3.0.5.8, alpha | Alpha, and the End is already changed by Nullscape and YUNG's Better End Island. |
| `sky-villages` | 1.0.6, 2024-08-22 | Fine, but older than Sky Whale Ship and a similar idea. Take one. |
| `macaws-aurora`, `stargazer` | needs `addonslib` / `starlib` | New libraries. |

Not re-proposed (already rejected or waiting on an owner decision): everything in the 12-07 and 12-06 "Checked and rejected" tables, including `ad-astra-more-structures`, `per-spatium`, `expanded-ae`, `ae2-things`, `applied-flux`, `mekanism-lasers`, `mekanism-unleashed` and `just-enough-mekanism-multiblocks`.

## Sources
- `scripts/candidates.py` output, run on 2026-12-08 (Modrinth and `--cf`). It queries `https://api.modrinth.com/v2/project/{slug}/version?loaders=["neoforge"]&game_versions=["1.21.1"]` and `https://api.cfwidget.com/minecraft/mc-mods/{slug}`.
- Discovery: `https://api.modrinth.com/v2/search?query={term}&facets=[["categories:neoforge"],["versions:1.21.1"],["project_type:mod"]]&index=downloads` for the terms listed at the top. CurseForge: web search `site:curseforge.com Ad Astra addon NeoForge 1.21.1`.
- Stellar View: https://api.modrinth.com/v2/project/stellarview · version `g6rSPP7e` · jar `Stellar.View-1.21.1-0.5.3-NeoForge.jar` (mods.toml, `assets/*/stellarview/view_centers/*.json`, lang) · source https://github.com/Povstalec/StellarView
- Exposure: https://api.modrinth.com/v2/project/exposure · version `tjX0GpFW` · jar `exposure-neoforge-1.21.1-1.9.21.jar` (mods.toml, lang item ids, mixin target classes) · source https://github.com/mortuusars/Exposure
- Exposure: Space: https://api.modrinth.com/v2/project/exposure-space · version `XZ2VmwVn` · jar `exposure-space-neoforge-1.5.0.jar` (mods.toml, lang, `recipe/*.json`, `advancement/*.json`, `cosmic_event/*.json`, `cosmic_object/` count, `exposure_space*.mixins.json`, `ViewfinderState` and `CosmicSkyRenderer` bytecode)
- Applied Create: https://api.modrinth.com/v2/project/applied-create (body) · version `rqrW3P8C` · jar `appliedcreate-1.21.1-1.1.8.jar` (mods.toml, lang, all 43 recipes, `tags/item/p2p_attunements/stress_p2p_tunnel.json`, `data/minecraft/tags/blocks/mineable/pickaxe.json`)
- Mekanism Curios: https://api.modrinth.com/v2/project/mekanism-curios · version `SCc0MUEv` · jar `mekanismcurios-1.21.1-1.2.1.jar` (mods.toml, `curios/slots/*.json`, `tags/item/{qio,teleporter}.json`, mixin bytecode) · pack jar `Mekanism-1.21.1-10.7.19.85.jar` (target classes) · source https://github.com/TonimatasDEV/MekanismCurios
- Sky Whale Ship: https://api.modrinth.com/v2/project/sky-whale-ship (body) · version `a6Zub3tW` · jar `sky_whale_ship-neoforge-1.21.1.jar` (mods.toml, `worldgen/structure/*.json`, `worldgen/structure_set/*.json`, all 27 `structure/*.nbt`: DataVersion, palette namespaces, block-entity loot tables, entities, `StructurePlacer` bytecode)
- Nyctophobia: version `NUshrhit` · jar `nyctophobia-neoforge-mc1.21.1-2.0.1.jar` (`data/nyctophobia/worldgen/biome/{eroded_haunted_forest,burnt_forest}.json`, `pack.mcmeta`, `Nyctophobia`, `NBiomes`, `NDataGen`, `NDynamicRegistryProvider` bytecode) · source https://github.com/finallion/Nyctophobia
- Paxi ordering: pack jar `Paxi-1.21.1-NeoForge-5.1.3.jar` (`PaxiRepositorySource`: `PackSelectionConfig(true, Pack.Position.TOP, false)`; `MixinPackRepositoryNeoForge`: `@Inject(at=RETURN)` on `rebuildSelected`, `Pack$Position.insert`) · source https://github.com/YUNGNICKYOUNG/Paxi · precedent: `packs/bones-ascension/overrides/config/paxi/datapacks/bones-worldgen/` and `docs/ideas-2026-11-25.md`; server log `build/bones-ascension-server/logs/latest.log` ("Found new data pack bones-worldgen")
- Vanilla and NeoForge behaviour (pack server libraries): `server-1.21.1-20240808.144430-srg.jar` (`ShapedRecipePattern$Data` row-width check, used to validate every recipe above; `Stray.checkStraySpawnRules` → `canSeeSky`) · `neoforge-21.1.265-universal.jar` (`BiomeModifiers$RemoveSpawnsBiomeModifier`, `$AddSpawnsBiomeModifier`; `remove_spawns` / `add_spawns` ids in `NeoForgeMod`)
- Ad Astra: Planets: https://www.curseforge.com/minecraft/mc-mods/ad-astra-planets (description, files page) · jar `adastraplanets-1.21.1-1.0.1.jar` from `edge.forgecdn.net/files/9581/943/` (mods.toml) · source https://github.com/duduslugee/ad-astra-planets
- Rejected-row data: Modrinth version endpoints for `me-beam-former` (`qA81ofpM`; jar lang and 5 recipes), `ae2-import-export-card` (`CuP91rXX`; jar lang, guide), `mekanism_extra` (`pAhRkKkn`; jar lang), `mekanismmoremodules` (`L1lwMLeW`; recipe paths), `ae2-omni-cells` (`k444ySGT`; jar lang), `extendedae-plus` (`Bm8LwH2q`; mods.toml) · pack jars `ExtendedAE-1.21-2.2.35-neoforge.jar` (lang `wireless_connect`), `ae2wtlib-19.5.1.jar` (lang `magnet_card`, `restock`, `quantum_bridge_card` "unlimited range"), `Evolved Mekanism-1.21.1-1.3.0-fix3.jar` (lang).
- Pack context: `packs/bones-ascension/pack.json` (chapter counts), `packs/bones-ascension/modids.json`, `packs/bones-ascension/locate.json`, `packs/bones-ascension/packwiz/mods/*.pw.toml`, `docs/research/2026-12-07-candidates.md`, `docs/ideas-*.md` (latest `docs/ideas-2026-12-07.md`).

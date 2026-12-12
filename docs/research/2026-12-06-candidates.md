# Candidate mods, 2026-12-06

For: Bones Ascension 0.42.0 (NeoForge 1.21.1, loader 21.1.265, 247 mods). Research only: nothing here is in `pack.json` yet.

How the candidates were checked:
- `python3 scripts/candidates.py` (Modrinth). It reports the NeoForge 1.21.1 build, its release type and date, downloads, and any required dependencies missing from the pack.
- The Modrinth API v2 search, project and version endpoints, listed under Sources. Candidates were found by searching `categories:neoforge` + `versions:1.21.1` sorted by downloads for "aether", "ad astra", "create" and "delight", plus a list of common big-pack QoL/visual mods.
- The release jar of each recommended mod, downloaded to `/tmp/claude-0/research-jars/2026-12-06/`. I read its `META-INF/neoforge.mods.toml`, `data/*/worldgen/structure*/*.json`, `data/*/tags/worldgen/biome/*.json` and `assets/*/lang/en_us.json`. Every structure id and item id below comes from those files. Required versions were compared with the jar filenames the pack locks in `packs/bones-ascension/packwiz/mods/*.pw.toml`.
- `packs/bones-ascension/modids.json` was scanned for `incompatible` entries that name any new mod id. None do, and none of the new jars declare an incompatibility.

Rules applied: a release build (not beta or alpha), newest file older than 48 hours (cutoff 2026-12-04), no library the pack doesn't already have, no overlap with a current mod, and a fit with a quest chapter. Every candidate was also checked against the "Checked, not added" lists in `docs/ideas-*.md`. None of the six recommended slugs appears in any of them. Chapter counts drove the search: Skyward has 2 mods, Space Race 2, Programming 5, Homestead 16.

## Recommended

| # | Slug | Source | Version (NeoForge 1.21.1) | Date | Downloads | Deps (required) | Chapter | Why |
|---|---|---|---|---|---|---|---|---|
| 1 | `rustic-delight` | Modrinth | 1.7.1 (`sAaG4pSA`), release | 2026-07-31 | 3,099,742 | `farmers-delight` (in pack; jar wants `farmersdelight` `[1.3.1,)`) | homestead | Farmer's Delight add-on with three new crops (cotton, coffee, bell peppers in six colours), each found wild in the world, plus pancakes, cheesecakes, coffee drinks and fried food. It gives Homestead a "go find wild coffee in a jungle" quest line. None of the pack's food mods (Brewin' and Chewin', Ocean's/End's/Ars Delight, Central Kitchen, Confectionery, Bitterballen, Garnished) adds coffee, cotton or peppers. |
| 2 | `rechiseled-create` | Modrinth | 1.1.1-neoforge-mc1.21 (`VnOezhJR`), release | 2026-06-22 | 3,061,522 | `rechiseled` and `create` (both in pack) | brass-age | Bridges two mods the pack already has. It adds the **Mechanical Chisel**, which automates Rechiseled variants with rotational power, plus Rechiseled variants of Create's stones (asurine, crimsite, ochrum and so on) and windows. Its 57 blocks stay modest, compared with Create Encased's 795. |
| 3 | `explore-ruins-aether` | Modrinth | 1.0.0 (`hXttxA3w`), release | 2025-08-15 | 504,424 | `aether` (in pack, 1.5.10). The jar itself requires only neoforge and minecraft. | skyward | Skyward is the thinnest chapter (2 mods). This data-driven jar (149 KB, two classes) adds seven surface structures to the Aether: Valkyrie Ship, Valkyrie Library, Small Hellfire Dungeon, Moa Nest, Sky Lake, Holy Shrine and Holystone Circle. Their loot is Aether items (Moa egg, Zanite sword and gemstone). That gives Skyward `/locate` targets between the Bronze and Silver dungeons. Its structure set keeps 3 chunks away from `aether:silver_and_gold_dungeons`. |
| 4 | `subtle-effects` (visual) | Modrinth | 1.15.3 (`1Cj3QYAu`), release | 2026-11-17 | 13,480,255 | `fzzy-config` (in pack, 0.7.7+fix1; jar wants `[0.7.7+1.21,)`, client side) | core | Small particle and sound details: fireflies, campfire, candle and furnace sparks, sleeping "Zzz", water particles that match the biome colour, and more. Each one can be turned off. It has built-in particle culling. The owner watches daily screenshots, and this makes every base and village shot look alive. Client required, server optional: the description says some details only show when the server has it too, so ship it as `side: both`. |
| 5 | `particle-rain` (visual) | Modrinth | v4.0.4+1.21.1-neoforge (`DW2m22Qi`), release | 2026-11-19 | 23,713,497 | none | core | Replaces vanilla weather with particle effects: rain that falls at an angle in the wind, slowly turning snow, heavier variants during storms, and extra fog, wind and sandstorm effects (project body). It has an in-game config (`/particlerain`). Client only (server_side `unsupported`; mods.toml marks neoforge `side = "CLIENT"`). MIT, and the source is public. |
| 6 | `badoptimizations` (perf) | Modrinth | 3.0.1 (`vMfAKInY`), release | 2026-11-28 | 50,055,416 | none (the jar's mods.toml depends only on minecraft `[1.20.6,1.21.8]`) | core | Client micro-optimizations: it caches the lightmap and sky colour, and skips the four debug renderers (bees, game events, game test, villager AI) when they're idle. It doesn't replace any renderer, so it sits alongside Sodium, ImmediatelyFast, ModernFix and Entity Culling, all already in the pack. Client only (server_side `unsupported`). |

### Quest and `/locate` ids (from the jars)

| Slug | Structure ids for `locate.json` / FTB structure tasks | Item ids for quest tasks |
|---|---|---|
| `rustic-delight` | none. Wild crops are features gated by biome tags: `rusticdelight:has_wild_coffee` and `has_wild_bell_peppers` = `#minecraft:is_jungle`/`#c:is_jungle`, `has_wild_cotton` = `#minecraft:is_forest`/`#c:is_forest`. | `rusticdelight:coffee_beans`, `rusticdelight:coffee`, `rusticdelight:cotton_boll`, `rusticdelight:cotton_seeds`, `rusticdelight:bell_pepper_red`, `rusticdelight:bell_pepper_seeds`, `rusticdelight:coffee_pancake`, `rusticdelight:pancakes` (block) |
| `rechiseled-create` | n/a | `rechiseledcreate:mechanical_chisel` |
| `explore-ruins-aether` | under `aether:the_aether`: `explore_ruins_aether:valkyrie_ship`, `explore_ruins_aether:valkyrie_library`, `explore_ruins_aether:small_hellfire_dungeon`, `explore_ruins_aether:moa_nest`, `explore_ruins_aether:sky_lake`, `explore_ruins_aether:holy_shrine`, `explore_ruins_aether:holystone_circle` (all biome `#aether:is_aether`, step `surface_structures`; set `explore_ruins_aether:aether_structures`, spacing 15, separation 9, frequency 0.2) | none of its own (the lang file is `{}`). Loot from the `chests/moa_nest`, `sky_lake`, `small_hellfire_dungeon` tables includes `aether:white_moa_egg`, `aether:zanite_sword`, `aether:zanite_gemstone`. |
| `subtle-effects` | n/a | n/a |
| `particle-rain` | n/a | n/a |
| `badoptimizations` | n/a | n/a |

### Notes before adding
- **Explore Ruins Aether is an MCreator mod with no source repo** (the Modrinth `source_url` is null), and 1.0.0 is its only 1.21.1 build. Its structure `.nbt` files carry saved entities with legacy Forge-era attachment and attribute ids (`forge:entity_gravity`, `forge:step_height_addition`, `structure_gel:gel_entity`, `twilightforest:cap_shield`, `curios:inventory`). `cockatrice_nest.nbt` also names `dragonsurvival:entitystatehandler`, but that template isn't in any structure set. Unknown ids like these usually just log a warning. Still, after adding it, run the boot test with the seven ids under `aether:the_aether` in `locate.json`, and visit a Valkyrie Ship once. With frequency 0.2 the structures are rare, so watch the `_max_distance: 8000` check.
- **Rustic Delight cotton and string:** if cotton gets a string recipe, check it against Comforts and Supplementaries in EMI. Almost Unified needs nothing; the crops are unique.
- **Subtle Effects and Particle Rain together:** both are particle mods, but they don't overlap. Particle Rain handles weather, and Subtle Effects handles block and entity details. The Particle Rain table says Iris shader support depends on the shader pack, and Iris doesn't do PBR on particles. The client tour runs without shaders, so this doesn't affect screenshots. On software rendering in the cloud client, more particles cost frames. If the tour slows down, turn the density down in `overrides/config`.
- **BadOptimizations and Sable:** Sable declares incompatibilities with other renderers (embeddium, celeritas, scalablelux) but not with BadOptimizations. BadOptimizations only touches lightmap and sky-colour updates. Do one client boot and the first tour stop before shipping it.
- **fzzy_config version check:** Subtle Effects wants `[0.7.7+1.21,)` and the pack has `0.7.7+fix1+1.21+neoforge`. Under Maven ComparableVersion rules, the qualifier `+fix…` sorts after `+`, so it should satisfy the range. The boot test confirms it.
- **Load order:** every recommended jar declares `neoforge` ranges that 21.1.265 satisfies. The highest is Subtle Effects at `[21.1.200,)`; Rustic Delight needs `[21.1.219,)`.
- **Sides:** `particle-rain` and `badoptimizations` are `side: client`. `subtle-effects` is `side: both` (its required `fzzy_config` dependency is client-side in the toml, and fzzy-config is already `both`). The other three are `both`.

## Checked and rejected

| Slug | Result | Reason |
|---|---|---|
| `aether-protect-your-moa` | 1.21.1-1.0.0-neoforge, release, 2024-12-31, 2.1M dl, needs `aether` (in pack) | Good alternate for Skyward. It's from The Aether Team, with Moa armor in leather, iron, gold, diamond, zanite and gravitite (`aether_protect_your_moa:zanite_moa_armor` and so on). Held to keep the batch at six. Only one build, from 2024, but the Aether is frozen at 1.21.1 too. |
| `chefs-delight` | 1.0.6, release, 2026-10-03, 9.7M dl, needs `farmersdelight` | Adds only two villager professions (Chef, Cook) and no items. That's thin quest value next to Rustic Delight. Alternate if CTOV towns should trade food. |
| `create-encased` | 1.21.1-1.10.1-fix1, release, 2026-11-17, 2.7M dl | 795 blocks (every casing × every shaft/cog/pipe) would flood EMI. Decorative only. |
| `create-design-n-decor`, `create-framed` | releases 2026-05-28 / 2026-07-08 | Decor overlaps Create Deco, Copycats and FramedBlocks, which are all in the pack. |
| `createbetterfps` | 1.1.5, release, 2026-09-19 | Only helps with a shaderpack on. Sable and Flywheel already change Create rendering, so there's a risk for little gain. |
| `cultural-delights`, `miners-delight`, `fruits-delight` | releases 2026-11-05 / 2026-04-29 / 2026-11-24 | Fine alternates. Only one Farmer's Delight crop add-on per run. |
| `enders-delight` | 1.3.1, release | Overlaps `ends-delight`, which is in the pack. |
| `storage-delight`, `crate-delight` | releases | Kitchen furniture and crates. Overlap Handcrafted and Functional Storage. |
| `more-delight`, `corn-delight` | releases | Need `delight-lib` / `mmlib` (new libraries). |
| `attributefix` | 21.1.3, release | Needs `bookshelf-lib` and `prickle` (new libraries). |
| `just-zoom` | 3.1.0, release | Needs `konkrete` (new library). |
| `ambientsounds` | 6.3.11, release | Needs `creativecore` (new library). |
| `lambdynamiclights` | 4.8.11+1.21.1 | Needs `fabric-api` for this build. |
| `noisium` | 2.3.0, 2024-08-21 | Stale, and it touches the same noise code as Tectonic and Terralith. |
| `create-dreams-and-desires` | 2.3a-BETA (marked release on Modrinth) | The version name says beta. |
| `the-aethers-delight` | 0.1.4.2 | Beta. |
| `create-mechanical-spawner` | 1.21.1-1.3.2-6.0.10 | Beta, and it needs `mechanicals-lib`. |
| `unlimitedperipheralworks` | 1.21.1-1.9.2 | Alpha (Programming chapter idea). |
| `aether-villages` | 1.0.8, 2024-11-12 | Unchanged since the earlier rejection (last build 2024). |
| `integrated-aether` | 1.0.2, release, 2026-11-29, 431 dl | Too new to trust (431 downloads). Check again in a few weeks. |
| `mekanism-ad-astra-ores`, `ad-astra-more-structures` | releases 2026-10-03 / 2026-09-15, 236k / 69k dl | Low downloads. The Space Race chapter could use them later, after a check against Mekanism ore generation and Almost Unified. |
| `fallingleaves`, `visuality`, `create-vintage-improvements`, `create-track-map`, `zoomify`, `ancient-aether` | Modrinth | 0 NeoForge 1.21.1 builds. |
| `mynethersdelight`, `aether-redux`, `lost-aether-content`, `let-me-despawn`, `vintage-improvements`, `create-train-utilities` | Modrinth | Not on Modrinth under these slugs. Not followed up. |

Not re-proposed (already rejected or awaiting an owner decision): repurposed-structures-forge, born-in-chaos, galosphere, integrated-villages, tidal-towns, better-archeology, mobs-of-mythology, kobolds, sparsestructures, the-undergarden, incendium, relics-mod, naturalist, chipped, storage-drawers, corail-tombstone, enchantment-descriptions, hexerei, expanded-delight, regions-unexplored, natures-spirit, yungs-better-caves, idas, towns-and-towers, mutant-monsters, serene-seasons, Apotheosis, Gateways, Oritech, MineColonies, Distant Horizons.

## Sources
- `scripts/candidates.py` output, run on 2026-12-06. It queries `https://api.modrinth.com/v2/project/{slug}/version?loaders=["neoforge"]&game_versions=["1.21.1"]`.
- Discovery: `https://api.modrinth.com/v2/search?query={aether|ad astra|create|delight}&facets=[["categories:neoforge"],["versions:1.21.1"],["project_type:mod"]]&index=downloads&limit=40`.
- Rustic Delight: https://api.modrinth.com/v2/project/rustic-delight · https://api.modrinth.com/v2/version/sAaG4pSA · jar `rusticdelight-neoforge-1.21-1.7.1.jar` (https://cdn.modrinth.com/data/foa4fGIH/versions/sAaG4pSA/) · source https://github.com/PhantomWing/RusticDelight
- Rechiseled: Create: https://api.modrinth.com/v2/project/rechiseled-create · https://api.modrinth.com/v2/version/VnOezhJR · jar `rechiseledcreate-1.1.1-neoforge-mc1.21.jar` (mods.toml: `supermartijn642corelib` `>=1.1.20 <1.2.0`, `rechiseled` `>=1.2.0`, `create` `>=6.0.4`; the pack locks corelib 1.1.26b and rechiseled 1.2.6) · source https://github.com/SuperMartijn642/RechiseledCreate
- Explore Ruins Aether: https://api.modrinth.com/v2/project/explore-ruins-aether · https://api.modrinth.com/v2/version/hXttxA3w (deps: `aether` required, `aether-basic-ores` optional) · jar `explore_ruins_aether-1.0.0-neoforge-1.21.1.jar` (https://cdn.modrinth.com/data/spwhkPqk/versions/hXttxA3w/) · structure set `data/explore_ruins_aether/worldgen/structure_set/aether_structures.json` · the pack locks `aether-1.21.1-1.5.10-neoforge.jar`
- Subtle Effects: https://api.modrinth.com/v2/project/subtle-effects (body: "some extra features and details only work if the mod is also installed on the server") · https://api.modrinth.com/v2/version/1Cj3QYAu · jar `SubtleEffects-neoforge-1.21.1-1.15.3.jar` · source https://github.com/MincraftEinstein/SubtleEffects
- Particle Rain: https://api.modrinth.com/v2/project/particle-rain (body: shader support table) · https://api.modrinth.com/v2/version/DW2m22Qi · jar `particlerain-4.0.4+1.21.1-neoforge.jar` · source https://github.com/PigCart/particle-rain
- BadOptimizations: https://api.modrinth.com/v2/project/badoptimizations (body: debug renderers, lightmap and sky-colour caching) · https://api.modrinth.com/v2/version/vMfAKInY · jar `BadOptimizations-3.0.1-1.20.6-1.21.8.jar` · source https://github.com/imthosea/BadOptimizations/
- Dependency id lookup: https://api.modrinth.com/v2/projects?ids=["hYykXjDp","YhmgMVyu","XrpsNJah","R2OftAxM","LNytGWDc","B0g2vT6l"] (fzzy-config, aether, aether-basic-ores, farmers-delight, create, rechiseled)
- Rejected-row data: `https://api.modrinth.com/v2/project/{aether-protect-your-moa,chefs-delight,create-encased}` and their versions (`Xwkxbf1A`, `N8hZwT7r`, `tFR79nyG`; jars read for lang/mods.toml), and the `candidates.py` output for the rest.
- Pack context: `packs/bones-ascension/pack.json`, `packs/bones-ascension/locate.json`, `packs/bones-ascension/modids.json`, `packs/bones-ascension/packwiz/mods/*.pw.toml`, `docs/research/2026-12-05-candidates.md`, `docs/ideas-*.md` (latest `docs/ideas-2026-12-05.md`).

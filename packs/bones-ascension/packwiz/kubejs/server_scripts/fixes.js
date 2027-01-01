// Bones Ascension repairs for recipes that a mod ships broken.
// Checked in-game by live.json, so an upstream fix or change shows up in the boot test.

ServerEvents.recipes(event => {
  // Create: Interiors 0.6.1: these recipes are still in data/interiors/recipes/, which 1.21.1 doesn't read,
  // so the wall-mounted table, the kelp seats and Seatwood Planks can't be made.
  const planks = '#minecraft:planks'
  const slab = '#minecraft:wooden_slabs'
  const kelp = 'minecraft:dried_kelp'
  event.shaped('4x interiors:wall_mounted_table', ['#X#'], { '#': planks, X: slab })
    .id('bonesascension:fixes/wall_mounted_table')
  event.shaped('3x interiors:seatwood_planks', ['#X', 'X#'], { '#': planks, X: slab })
    .id('bonesascension:fixes/seatwood_planks')
  event.shapeless('interiors:kelp_seat', [kelp, slab]).id('bonesascension:fixes/kelp_seat')
  event.shapeless('interiors:kelp_chair', [kelp, slab, planks]).id('bonesascension:fixes/kelp_chair')
  event.shapeless('interiors:kelp_chair', ['interiors:kelp_seat', planks]).id('bonesascension:fixes/kelp_chair_from_seat')
  event.shapeless('interiors:kelp_floor_chair', [slab, slab, kelp]).id('bonesascension:fixes/kelp_floor_chair')
  event.shapeless('interiors:kelp_floor_chair', [slab, 'interiors:kelp_seat']).id('bonesascension:fixes/kelp_floor_chair_from_seat')

  // Create Deco 2.1.3: white dye is written as {"id": ...}, so a dyed placard can't go back to Create's.
  event.shapeless('create:placard', ['#createdeco:placards', 'minecraft:white_dye'])
    .id('bonesascension:fixes/placard')

  // Malum 1.8.2: the four Occultism chalk repairs still say "inputs"; the repair pylon reads "validItems".
  const chalks = {
    white: { count: 1, item: 'occultism:burnt_otherstone' },
    gold: { count: 1, tag: 'c:dusts/gold' },
    purple: { count: 2, tag: 'c:dusts/obsidian' },
    red: { count: 1, item: 'occultism:afrit_essence' }
  }
  Object.keys(chalks).forEach(color => {
    event.custom({
      type: 'malum:spirit_repair',
      durabilityPercentage: 1,
      repairMaterial: chalks[color],
      spirits: [{ type: 'malum:arcane', count: 8 }],
      validItems: ['occultism:chalk_' + color]
    }).id('bonesascension:fixes/chalk_' + color)
  })

  // Malum 1.8.2: the five Undergarden gear repairs name their spirits without "malum:" and pick the gear by a regex
  // that the parser only accepts next to "validItems". Costs are Malum's own.
  const tools = ['sword', 'pickaxe', 'axe', 'shovel', 'hoe']
  const armor = ['helmet', 'chestplate', 'leggings', 'boots']
  const gardenGear = {
    cloggrum: { durability: 0.5, item: 'cloggrum_ingot', count: 2, spirits: { earthen: 12 }, gear: tools.concat(armor, ['battleaxe', 'shield']) },
    froststeel: { durability: 0.5, item: 'froststeel_ingot', count: 2, spirits: { aqueous: 8, arcane: 4 }, gear: tools.concat(armor) },
    utherium: { durability: 0.5, item: 'utherium_crystal', count: 2, spirits: { arcane: 12, infernal: 12 }, gear: tools.concat(armor) },
    forgotten: { durability: 0.75, item: 'forgotten_ingot', count: 1, spirits: { earthen: 20, arcane: 12, eldritch: 2 }, gear: tools.concat(['battleaxe']) }
  }
  const gardenRepair = (name, r, items) => event.custom({
    type: 'malum:spirit_repair',
    durabilityPercentage: r.durability,
    repairMaterial: { item: 'undergarden:' + r.item, count: r.count },
    spirits: Object.keys(r.spirits).map(s => ({ type: 'malum:' + s, count: r.spirits[s] })),
    validItems: items
  }).id('bonesascension:fixes/repair_' + name)
  Object.keys(gardenGear).forEach(metal =>
    gardenRepair(metal, gardenGear[metal], gardenGear[metal].gear.map(g => `undergarden:${metal}_${g}`)))
  gardenRepair('slingshot', { durability: 0.5, item: 'twistytwig', count: 1, spirits: { earthen: 2 } }, ['undergarden:slingshot'])

  // Malum 1.8.2: milling Grim Talc names its results "item"; Create reads "id".
  event.custom({
    type: 'create:milling',
    ingredients: [{ item: 'malum:grim_talc' }],
    processing_time: 100,
    results: [
      { id: 'minecraft:bone_meal', count: 6 },
      { id: 'minecraft:yellow_dye', chance: 0.25 },
      { id: 'minecraft:bone_meal', count: 4, chance: 0.25 }
    ]
  }).id('bonesascension:fixes/grim_talc_milling')

  // Almost Unified used to widen every ore's own recipe to the whole ore tag, so one ore matched up to eight crushing
  // recipes and Create ran whichever came first. c:ores is out of its tag list now; the ores below have no recipe of
  // their own and only worked by that accident. live.json checks both halves.

  // Spelunkery 0.4.5 keeps its Create recipes in data/create/recipes/, which 1.21.1 doesn't read, and Eternal Starlight
  // has none for its redstone. They crush like the ordinary ore and leave their own stone.
  const yields = {
    coal: { time: 150, main: 'minecraft:coal', count: 1, chance: 0.75 },
    zinc: { time: 250, main: 'create:crushed_raw_zinc', count: 1, chance: 0.75 },
    diamond: { time: 350, main: 'minecraft:diamond', count: 1, chance: 0.75 },
    emerald: { time: 350, main: 'minecraft:emerald', count: 1, chance: 0.75 },
    lapis: { time: 250, main: 'minecraft:lapis_lazuli', count: 10, chance: 0.5 },
    redstone: { time: 250, main: 'minecraft:redstone', count: 6, chance: 0.5 },
    iron: { time: 250, main: 'create:crushed_raw_iron', count: 1, chance: 0.75 },
    gold: { time: 250, main: 'create:crushed_raw_gold', count: 1, chance: 0.75, nuggets: 2 },
    copper: { time: 250, main: 'create:crushed_raw_copper', count: 5, chance: 0.25 }
  }
  const every = Object.keys(yields)
  // The Undergarden's own ores give what mining them gives, with the same bonus. Not part of "every".
  const gardenYields = {
    cloggrum: 'undergarden:raw_cloggrum',
    froststeel: 'undergarden:raw_froststeel',
    regalium: 'undergarden:regalium_crystal',
    utherium: 'undergarden:utheric_cluster',
    rogdorium: 'undergarden:rogdorium'
  }
  Object.keys(gardenYields).forEach(metal => {
    yields[metal] = { time: 250, main: gardenYields[metal], count: 1, chance: 0.75 }
  })
  const stones = {
    andesite: every,
    diorite: every,
    granite: every,
    tuff: every,
    calcite: ['redstone'],
    sandstone: ['lapis'],
    smooth_basalt: ['diamond']
  }
  const crushOre = (ore, metal, stone) => {
    const y = yields[metal]
    event.custom({
      type: 'create:crushing',
      ingredients: [{ item: ore }],
      processing_time: y.time,
      results: [
        { id: y.main, count: y.count },
        { id: y.main, chance: y.chance },
        { id: 'create:experience_nugget', count: y.nuggets || 1, chance: 0.75 },
        { id: stone, chance: 0.125 }
      ]
    }).id(`bonesascension:fixes/crushing_${ore.split(':')[1]}`)
  }
  Object.keys(stones).forEach(stone => stones[stone].forEach(metal =>
    crushOre(`spelunkery:${stone}_${metal}_ore`, metal, `minecraft:${stone}`)))
  ;['grimstone', 'voidstone', 'eternal_ice', 'haze_ice'].forEach(stone =>
    crushOre(`eternal_starlight:${stone}_redstone_ore`, 'redstone', `eternal_starlight:${stone}`))

  // The Undergarden has no Create recipes at all.
  const garden = {
    depthrock: ['coal', 'iron', 'gold', 'diamond', 'cloggrum', 'regalium', 'utherium'],
    shiverstone: ['coal', 'iron', 'diamond', 'cloggrum', 'froststeel', 'regalium', 'utherium'],
    dreadrock: ['utherium', 'rogdorium'],
    tremblecrust: ['utherium']
  }
  Object.keys(garden).forEach(stone => garden[stone].forEach(metal =>
    crushOre(`undergarden:${stone}_${metal}_ore`, metal, `undergarden:${stone}`)))

  // Mekanism Ad Astra Ores: the planet ores have no furnace recipe.
  const planets = {
    osmium: ['mercury', 'moon', 'glacio'],
    tin: ['moon', 'mars', 'glacio'],
    lead: ['venus', 'mercury', 'glacio'],
    uranium: ['mercury', 'venus', 'glacio', 'mars']
  }
  Object.keys(planets).forEach(metal => planets[metal].forEach(planet => {
    const ore = `mekanismaaa:${planet}_${metal}_ore`
    event.smelting(`mekanism:ingot_${metal}`, ore).xp(0.6).id(`bonesascension:fixes/smelting_${planet}_${metal}_ore`)
    event.blasting(`mekanism:ingot_${metal}`, ore).xp(0.6).id(`bonesascension:fixes/blasting_${planet}_${metal}_ore`)
  }))
})

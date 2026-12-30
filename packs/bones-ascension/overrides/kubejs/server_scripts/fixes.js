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
})

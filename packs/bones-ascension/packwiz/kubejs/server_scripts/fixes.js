// Bones Ascension repairs for recipes that a mod ships broken.
// Checked in-game by live.json, so an upstream fix or change shows up in the boot test.

ServerEvents.recipes(event => {
  // Mekanism Weapons 4.3: the Bow Limb pattern has rows of different widths
  // ("   ", "s", " g "), so the recipe never loads and the Meka-Bow can't be made.
  event.shaped('mekaweapons:bow_limb', [
    's ',
    ' g'
  ], {
    s: 'minecraft:string',
    g: '#c:glass_panes'
  }).id('bonesascension:fixes/bow_limb')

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

// Bones Ascension progression gates. Shipped as an override, so it lands in
// the instance's kubejs/server_scripts/ on every Prism launch.
// Quest: industrial-revolution "Gate to Mekanism".

ServerEvents.recipes(event => {
  // Metallurgic Infuser: steel plates replace iron ingots, so Mekanism starts
  // after the Immersive Engineering steel age.
  event.remove({ id: 'mekanism:metallurgic_infuser' })
  event.shaped('mekanism:metallurgic_infuser', [
    'P#P',
    'ROR',
    'P#P'
  ], {
    P: '#c:plates/steel',
    '#': 'minecraft:furnace',
    R: '#c:dusts/redstone',
    O: '#c:ingots/osmium'
  }).id('bonesascension:gates/metallurgic_infuser')
})

ServerEvents.recipes(event => {
  // AE2 Inscriber: steel plates replace iron ingots, so digital storage starts
  // after the Immersive Engineering steel age, like Mekanism.
  // Quest: digital-storage (chapter 7, planned).
  event.remove({ id: 'ae2:network/blocks/inscribers' })
  event.shaped('ae2:inscriber', [
    'PBP',
    'C P',
    'PBP'
  ], {
    P: '#c:plates/steel',
    B: 'minecraft:piston',
    C: '#c:ingots/copper'
  }).id('bonesascension:gates/inscriber')

  // Digital Miner: one basic circuit becomes an AE2 Logic Processor, so the
  // Mekanism chapter crosses into digital storage. Quest: mekanism "Digital Miner".
  event.remove({ id: 'mekanism:digital_miner' })
  event.shaped('mekanism:digital_miner', [
    'ALA',
    'SRS',
    'TXT'
  ], {
    A: '#mekanism:alloys/atomic',
    L: 'ae2:logic_processor',
    S: 'mekanism:logistical_sorter',
    R: 'mekanism:robit',
    T: 'mekanism:teleportation_core',
    X: 'mekanism:steel_casing'
  }).id('bonesascension:gates/digital_miner')
})

ServerEvents.recipes(event => {
  // Mekanism More Machine Replicator: copies any item from UU-Matter, which
  // skips most of the pack. The chest becomes an antimatter pellet, so it
  // only arrives after the SPS and the antimatter line.
  // Quest: mekanism "Matter from Nothing". Fluid and chemical replicators keep
  // their own recipes: copying fluids and gases doesn't skip progression.
  // The replicating factories are crafted from a replicator, so they inherit the gate.
  event.remove({ id: 'mekmm:replicator' })
  event.shaped('mekmm:replicator', [
    'A#A',
    'CXC',
    'APA'
  ], {
    A: '#mekanism:alloys/atomic',
    '#': 'mekmm:uu_matter',
    C: '#c:circuits/ultimate',
    X: 'mekanism:steel_casing',
    P: 'mekanism:pellet_antimatter'
  }).id('bonesascension:gates/replicator')
})

ServerEvents.recipes(event => {
  // Ad Astra rocket tiers. Each engine is crafted from the one below it, so
  // swapping its fan for a part from another chapter gates every later rocket:
  //   Tier 2 (Mars):   desh engine needs a Mekanism elite control circuit
  //   Tier 3 (Venus):  ostrum engine needs an AE2 engineering processor
  //   Tier 4 (Glacio): calorite engine needs a Mekanism antimatter pellet (SPS)
  // Quests: space-race "The Red Planet", "Acid Rain" and "Interstellar".
  const engines = [
    ['desh', '#c:circuits/elite', 'ad_astra:steel_engine'],
    ['ostrum', 'ae2:engineering_processor', 'ad_astra:desh_engine'],
    ['calorite', 'mekanism:pellet_antimatter', 'ad_astra:ostrum_engine']
  ]
  engines.forEach(([metal, part, below]) => {
    event.remove({ id: `ad_astra:${metal}_engine` })
    event.shaped(`ad_astra:${metal}_engine`, [
      '###',
      '#E#',
      'PFP'
    ], {
      '#': `#ad_astra:${metal}_plates`,
      E: below,
      F: 'ad_astra:fan',
      P: part
    }).id(`bonesascension:gates/${metal}_engine`)
  })
})

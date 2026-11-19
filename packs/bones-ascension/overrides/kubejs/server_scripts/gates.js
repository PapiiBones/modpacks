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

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

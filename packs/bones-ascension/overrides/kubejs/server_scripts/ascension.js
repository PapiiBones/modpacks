// Bones Ascension finale recipe. Quest: ascension "Ascension".
// A Creative Energy Cube from one capstone piece of every chapter and frontier:
// Mekanism antimatter, AE2 quantum core, the Wither's star, the Warden's heart,
// Cataclysm ignitium/cursium/void core and Eternal Starlight's starlit diamonds.

ServerEvents.recipes(event => {
  event.shaped('mekanism:creative_energy_cube', [
    'IPC',
    'QNH',
    'SVS'
  ], {
    I: 'cataclysm:ignitium_ingot',
    P: 'mekanism:pellet_antimatter',
    C: 'cataclysm:cursium_ingot',
    Q: 'advanced_ae:quantum_core',
    N: 'minecraft:nether_star',
    H: 'deeperdarker:heart_of_the_deep',
    S: 'eternal_starlight:starlit_diamond',
    V: 'cataclysm:void_core'
  }).id('bonesascension:ascension/creative_energy_cube')
})

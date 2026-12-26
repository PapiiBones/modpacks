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
})

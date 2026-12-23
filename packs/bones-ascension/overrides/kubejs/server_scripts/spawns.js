// Bones Ascension spawn rules. Shipped as an override, like gates.js.
// Quest: dungeon-delving "The Goatsucker".

// Mobs of Mythology lets chupacabras spawn at any light level in every
// temperate and hot biome. They hunt players and any animal, so without this
// they raid farms at noon. Natural spawns now wait for night wherever any sky
// light reaches (tree shade and porches too, so not canSeeSky). Dark caves,
// spawners, spawn eggs and commands are unchanged.
EntityEvents.checkSpawn('mobs_of_mythology:chupacabra', event => {
  if (String(event.type) != 'NATURAL') return
  if (event.level.isDay() && event.block.skyLight > 0) event.cancel()
})

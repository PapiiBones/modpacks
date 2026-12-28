// Bones Ascension: looks for Immersive Petroleum's oil outside of land generation.
// Quests: industrial-revolution "Black Gold" and "Strike Oil".
//
// Immersive Petroleum 4.5.0-39 searches for reservoirs while a chunk generates: a worker thread takes a
// lock and then asks the main thread for a biome. When the main thread is waiting for that same land, the
// world freezes for good (2026-12-27). The bones-worldgen datapack takes that step out of generation
// (data/immersivepetroleum/neoforge/biome_modifier/reservoir.json), and this script runs the mod's own search
// on the main thread, once for every new chunk. Remove both when the mod fixes it.

const $ChunkLoad = Java.loadClass('net.neoforged.neoforge.event.level.ChunkEvent$Load')
const $ServerLevel = Java.loadClass('net.minecraft.server.level.ServerLevel')
const $ReservoirSearch = Java.loadClass('flaxbeard.immersivepetroleum.common.world.FeatureReservoir')

// A chunk can finish while the main thread is in the middle of waiting for another one, so only note it here.
// The list lives in global (startup_scripts/reservoirs.js), so a /reload keeps it.

NativeEvents.onEvent($ChunkLoad, event => {
  if (event.isNewChunk() && event.level instanceof $ServerLevel) {
    global.bonesNewChunks.push([event.level, event.chunk.pos])
  }
})

// A chunk counts as new only once, so one that is skipped here never gets oil: search each on its own, and
// finish the list before the world closes. A chunk that completes while the server is already saving can still slip in
// after that; it belongs to a closed world, so it is dropped rather than searched in the next world's oil data.
function searchNewChunks(server) {
  if (global.bonesNewChunks.length == 0) return
  global.bonesNewChunks.splice(0).forEach(([level, pos]) => {
    if (level.server != server) return
    try {
      $ReservoirSearch.scanChunkForNewReservoirs(level, pos, level.random)
    } catch (e) {
      console.error(`Oil search failed in chunk ${pos}: ${e}`)
    }
  })
}

ServerEvents.tick(event => searchNewChunks(event.server))
ServerEvents.unloaded(event => searchNewChunks(event.server))

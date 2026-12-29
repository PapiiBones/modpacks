// The new chunks that server_scripts/reservoirs.js still has to search for oil. It is created here because only
// startup scripts may assign to global, and it has to outlive a /reload of the server scripts.
global.bonesNewChunks = []

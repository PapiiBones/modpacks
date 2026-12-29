// Naturalist cooks a lobster in a water cauldron over a fire in 5 seconds. Amendments makes that same cauldron boil and
// hurts whatever is in it, so the lobster died in 2 seconds and dropped only kelp. Let lobsters sit in boiling water.
// Quest: Rock Lobster. Checked by lobster-pot in live.json.
EntityEvents.beforeHurt('naturalist:lobster', event => {
  if (String(event.source.typeHolder().getRegisteredName()) == 'amendments:boiling') event.cancel()
})

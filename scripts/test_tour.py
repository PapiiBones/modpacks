"""Tests for client_shots' probe cache and client batches.

A full tour never finished in one run: probing 28 structures took 51 minutes, and the client's native
memory grew until the kernel killed it (2026-12-13, 12-20, 12-23).
"""
import pathlib, tempfile, unittest

from client_shots import load_cache, needs_restart, probe_key, save_cache


class ProbeCache(unittest.TestCase):
    def test_key_changes_with_anything_that_moves_the_answer(self):
        base = ("seed", "minecraft:the_end", "m:castle", (100, -200), (0, 0), 48)
        keys = {probe_key(*base)}
        for i, other in enumerate(["seed2", "minecraft:overworld", "m:hut", (101, -200), (5, 0), 32]):
            keys.add(probe_key(*base[:i], other, *base[i + 1:]))
        self.assertEqual(len(keys), 7)

    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / "probe-cache.json"
            self.assertEqual(load_cache(f), {})
            save_cache(f, {"b": (1, 2, 3), "a": (4, 5, 6)})
            self.assertEqual(load_cache(f), {"a": (4, 5, 6), "b": (1, 2, 3)})


class Batches(unittest.TestCase):
    def test_restart_after_a_full_batch(self):
        self.assertFalse(needs_restart(taken=7, batch=8))
        self.assertTrue(needs_restart(taken=8, batch=8))

    def test_batch_zero_never_restarts(self):
        self.assertFalse(needs_restart(taken=99, batch=0))


if __name__ == "__main__":
    unittest.main()

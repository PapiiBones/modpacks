"""Tests for client_shots' probe cache and client batches.

A full tour never finished in one run: probing 28 structures took 51 minutes, and the client's native
memory grew until the kernel killed it (2026-12-13, 12-20, 12-23).
"""
import datetime, pathlib, re, tempfile, unittest

from client_shots import default_out, for_player, hold_args, load_cache, needs_restart, part_of, passes, probe_key, refusal, save_cache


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


class Parts(unittest.TestCase):
    def test_parts_cover_every_stop_once_in_order(self):
        stops = list(range(94))
        parts = [part_of(stops, f"{n}/4") for n in range(1, 5)]
        self.assertEqual(sum(parts, []), stops)
        self.assertLessEqual(max(map(len, parts)) - min(map(len, parts)), 1)

    def test_parts_of_one_day_do_not_overwrite_each_other(self):
        day, root = datetime.date(2026, 12, 29), pathlib.Path("shots")
        self.assertEqual(default_out(root, day), root / "2026-12-29")
        self.assertEqual(len({default_out(root, day, f"{n}/3") for n in (1, 2, 3)}), 3)

    def test_a_part_that_does_not_exist_is_refused(self):
        for bad in ("0/4", "5/4", "x", "1"):
            with self.assertRaises(ValueError):
                part_of([1, 2], bad)


class Hold(unittest.TestCase):
    def test_reads_keys_and_seconds(self):
        self.assertEqual(hold_args("hold w 5"), (["w"], 5.0))
        self.assertEqual(hold_args("hold w+space 0.5"), (["w", "space"], 0.5))

    def test_other_commands_pass_through(self):
        for other in ("click", "sleep 5", "say hold w 5"):
            self.assertIsNone(hold_args(other))

    def test_a_bad_step_is_refused(self):
        for bad in ("hold w", "hold w+ 5", "hold w 0", "hold w 600", "hold w x"):
            with self.assertRaises(ValueError):
                hold_args(bad)


class Console:
    """A server console that gives the same answer to every command."""

    def __init__(self, *answers):
        self.answers, self.lines, self.sent = list(answers), ["Test passed (an older answer)"], []

    def send(self, cmd):
        self.sent.append(cmd)
        self.lines.append(self.answers.pop(0) if self.answers else "Test failed")

    def wait_for(self, pattern, timeout, since=0):
        return next((m for l in self.lines[since:] if (m := re.search(pattern, l))), None)


class ForPlayer(unittest.TestCase):
    def test_a_bare_selector_becomes_the_name(self):
        self.assertEqual(for_player("tp @p ~ ~2 ~"), "tp Bones ~ ~2 ~")

    def test_a_selector_with_arguments_stays(self):
        """"Bones[y=300]" is a syntax error, and the stop's check could never pass (2026-12-30)."""
        self.assertEqual(for_player("if entity @p[y=300,dy=9]"), "if entity @p[y=300,dy=9]")


class Expect(unittest.TestCase):
    """A stop's "expect" is a test of the quest step it plays."""

    def test_a_syntax_error_fails_at_once(self):
        srv = Console("if entity Bones[x=1]<--[HERE]", "Test passed")
        self.assertFalse(passes(srv, "if entity Bones[x=1]", tries=3, gap=0))
        self.assertEqual(len(srv.sent), 1)

    def test_passes_once_the_server_says_so(self):
        c = Console("Test failed", "Test passed")
        self.assertTrue(passes(c, "if entity @a[advancements={m:a=true}]", tries=3, gap=0))
        self.assertEqual(c.sent, ["execute if entity @a[advancements={m:a=true}]"] * 2)

    def test_an_older_answer_does_not_count(self):
        self.assertFalse(passes(Console("Test failed", "Test failed"), "if entity @a", tries=2, gap=0))


class Refusal(unittest.TestCase):
    def test_a_refused_client_is_recognised(self):
        line = ("[17:03:59] [Render thread/WARN] [minecraft/ClientCommonPacketListenerImpl]: Client disconnected with reason: "
                "The server send registries with unknown keys: ResourceKey[minecraft:menu / ae2:portable_air_cell]\n")
        self.assertIn("portable_air_cell", refusal(["loading\n", line]))

    def test_an_ordinary_log_is_not(self):
        self.assertIsNone(refusal(["Connecting to 127.0.0.1, 25565\n", "Loaded 12 advancements\n"]))


if __name__ == "__main__":
    unittest.main()

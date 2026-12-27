"""Tests for boot_test.LiveChecks: small in-game checks ("build this, expect that") sent to the console.

Run: python3 -m unittest discover -s scripts -p 'test_*.py'
"""
import unittest

from boot_test import LiveChecks, live_errors

P = "[16:30:44] [Server thread/INFO] [minecraft/MinecraftServer]: "
BUILD = {"name": "golem", "commands": ["setblock {x} {y} {z} minecraft:stone"], "test": "if entity @e[type=m:g]"}
CRAFT = {"name": "gate", "craft": ["m:a", None, "m:b"], "result": "m:out"}


def said(name, what):
    return f"{P}[Server] bones-live {what} {name}\n"


SPRINT = P + "Sprint completed with 900 ticks per second, or 1.1 ms per tick"


def begin(check):
    """A queue whose first check has started and whose chunk ticks blocks, with the commands that built it."""
    q = LiveChecks([check] if isinstance(check, dict) else check)
    q.start()
    q.feed(said(q.checks[0]["name"], "start"))
    q.feed(P + "Test passed")  # loaded
    return q, q.feed(P + "Test passed")  # the sand fell


class Commands(unittest.TestCase):
    def test_start_loads_the_chunk_before_building(self):
        cmd = LiveChecks([BUILD]).start()
        self.assertIn("forceload add 8 8\n", cmd)
        self.assertIn("execute if loaded 8 250 8\n", cmd)
        self.assertNotIn("setblock", cmd)

    def test_an_unloaded_chunk_is_asked_again_after_some_ticks(self):
        # 2026-12-24: a forceloaded chunk far from spawn was still generating, so 8 good builds "failed"
        q = LiveChecks([BUILD])
        q.start()
        q.feed(said("golem", "start"))
        again = q.feed(P + "Test failed")
        self.assertIn("tick sprint", again)
        self.assertNotIn("setblock", again)
        self.assertIn("if loaded", q.feed(SPRINT))
        sand = q.feed(P + "Test passed")
        self.assertEqual(sand, "fill 4 250 4 4 257 4 minecraft:air\nsetblock 4 258 4 minecraft:sand\nexecute if block 4 258 4 minecraft:air\n")

    def test_builds_only_after_the_sand_fell(self):
        # 2026-12-24: "if loaded" said yes, yet a crafter's block tick had not run after 400 sprinted ticks (2.5 s)
        q = LiveChecks([BUILD])
        q.start()
        q.feed(said("golem", "start"))
        q.feed(P + "Test passed")
        self.assertEqual(q.feed(P + "Test failed"), "tick sprint 20\n")
        self.assertEqual(q.feed(SPRINT), "execute if block 4 258 4 minecraft:air\n")
        self.assertIn("setblock 8 250 8 minecraft:stone", q.feed(P + "Test passed"))

    def test_a_chunk_that_never_loads_is_an_error(self):
        q = LiveChecks([BUILD])
        q.start()
        q.feed(said("golem", "start"))
        for _ in range(q.LOAD_TRIES):
            q.feed(P + "Test failed")
            q.feed(SPRINT)
        self.assertEqual(live_errors(q), ["golem: chunk never loaded"])

    def test_builds_on_a_floor_then_sprints(self):
        # the floor keeps a mob that comes alive from falling out of the test's radius
        _, cmd = begin(BUILD)
        self.assertLess(cmd.index("fill 4 249 4 12 249 12 minecraft:stone"), cmd.index("setblock 8 250 8 minecraft:stone\n"))
        self.assertTrue(cmd.endswith("tick sprint 40\n"))

    def test_clears_what_an_earlier_run_left(self):
        # boot_test keeps its world between runs: an old golem would pass the check for a broken recipe
        _, cmd = begin(BUILD)
        for clear in ("fill 4 250 4 12 258 12 minecraft:air", "execute positioned 8 250 8 run kill @e[type=!minecraft:player,distance=..12]"):
            self.assertLess(cmd.index(clear), cmd.index("setblock 8 250 8 minecraft:stone"))

    def test_craft_fills_a_crafter_and_powers_it_once_every_item_is_in(self):
        q, cmd = begin(CRAFT)
        self.assertIn('{Slot:0b,id:"m:a",count:1},{Slot:2b,id:"m:b",count:1}', cmd)
        self.assertTrue(cmd.endswith("execute if data block 8 252 8 Items[1]\n"))
        self.assertNotIn("redstone_block", cmd)
        cmd = q.feed(P + "Test passed")
        self.assertIn("minecraft:redstone_block", cmd)
        self.assertTrue(cmd.endswith("tick sprint 40\n"))

    def test_an_ingredient_that_no_longer_exists_is_an_error(self):
        # the crafter drops an unknown id without a word, so an "expect": false check would pass on an empty grid
        q, _ = begin(dict(CRAFT, expect=False))
        q.feed(P + "Test failed")
        self.assertIn("ingredient", live_errors(q)[0])

    def test_checks_get_their_own_spot(self):
        q, _ = begin([BUILD, dict(BUILD, name="two")])
        q.feed(SPRINT)
        q.feed(said("golem", "test"))
        self.assertIn("forceload add 24 8", q.feed(P + "Test passed"))


class Answers(unittest.TestCase):
    def run_one(self, check, lines):
        q, _ = begin(check)
        if "craft" in check:
            q.feed(P + "Test passed")  # every ingredient is in the crafter
        for line in lines:
            q.feed(line)
        return q

    @staticmethod
    def asked(name, answers):
        return [l for a in answers for l in (SPRINT, said(name, "test"), P + f"Test {a}")]

    def test_pass(self):
        q = self.run_one(BUILD, self.asked("golem", ["passed, count: 1"]))
        self.assertTrue(q.done)
        self.assertEqual(q.results, {"golem": "ok"})

    def test_a_slow_build_is_asked_again(self):
        # 2026-12-24: a crafter in a chunk that had just loaded fired later than 40 ticks (3 of 12 checks)
        q = self.run_one(BUILD, self.asked("golem", ["failed", "failed", "passed"]))
        self.assertEqual(q.results, {"golem": "ok"})

    def test_fail(self):
        q = self.run_one(BUILD, self.asked("golem", ["failed"] * LiveChecks.TEST_TRIES))
        self.assertEqual(live_errors(q), ["golem: the test failed"])

    def test_a_check_that_must_not_happen_waits_every_try(self):
        no = dict(CRAFT, expect=False)
        q = self.run_one(no, self.asked("gate", ["failed"] * (LiveChecks.TEST_TRIES - 1)))
        self.assertFalse(q.done)
        q = self.run_one(no, self.asked("gate", ["failed"] * LiveChecks.TEST_TRIES))
        self.assertEqual(q.results, {"gate": "ok"})

    def test_a_late_forbidden_craft_is_caught(self):
        q = self.run_one(dict(CRAFT, expect=False), self.asked("gate", ["failed", "passed"]))
        self.assertEqual(live_errors(q), ["gate: it happened, but must not"])

    def test_answers_to_earlier_commands_are_not_ours(self):
        # the kill-task entity checks print "Test failed" for every id, just before the first live check
        q = LiveChecks([BUILD])
        q.start()
        for line in [P + "Test failed", P + "Test passed", P + "give @a m:x<--[HERE]"]:
            self.assertIsNone(q.feed(line))
        self.assertEqual((q.results, q.done), ({}, False))

    def test_a_bad_command_is_an_error_even_if_the_test_would_pass(self):
        q = self.run_one(dict(BUILD, expect=False), [P + "...ock 8 250 8 m:gone<--[HERE]", SPRINT, said("golem", "test"),
                                                     P + "Test failed"])
        self.assertIn("COMMAND ERROR", live_errors(q)[0])

    def test_a_test_that_does_not_parse_is_an_error(self):
        q = self.run_one(BUILD, [SPRINT, said("golem", "test"), P + "...entity @e[type=m:g]<--[HERE]"])
        self.assertIn("COMMAND ERROR", live_errors(q)[0])

    def test_a_command_that_throws_is_an_error(self):
        q = self.run_one(BUILD, [SPRINT, said("golem", "test"), P + "An unexpected error occurred trying to execute that command"])
        self.assertIn("COMMAND ERROR", live_errors(q)[0])

    def test_expect_null_only_needs_an_answer(self):
        # a biome at a fixed spot depends on the seed; the check only proves that the id exists
        for a in ("passed", "failed"):
            self.assertEqual(self.run_one(dict(BUILD, expect=None), self.asked("golem", [a])).results, {"golem": "ok"})

    def test_a_check_that_never_answered_is_an_error(self):
        q = LiveChecks([BUILD])
        q.start()
        self.assertEqual(live_errors(q), ["golem: no answer"])


class CanaryColumn(unittest.TestCase):
    def test_the_column_under_the_sand_is_cleared_first(self):
        """A random world can have a mountain or a floating ship at Y 250: the sand then never falls (CI, 2026-12-27)."""
        q = LiveChecks([{"name": "a", "commands": ["setblock {x} 251 {z} minecraft:stone"], "test": "if entity @a"}])
        q.start()
        q.feed(P + "[Not Secure] [Server] bones-live start a")
        cmds = q.feed(P + "Test passed").splitlines()
        self.assertEqual(cmds[:2], ["fill 4 250 4 4 257 4 minecraft:air", "setblock 4 258 4 minecraft:sand"])


if __name__ == "__main__":
    unittest.main()

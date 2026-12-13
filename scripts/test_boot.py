"""Tests for boot_test's live item registry check.

Run: python3 -m unittest discover -s scripts -p 'test_*.py'
"""
import pathlib, tempfile, unittest

from boot_test import quest_item_failures, quest_item_ids, unknown_item


class RegistryCheck(unittest.TestCase):
    def test_quest_item_ids_reads_items_icons_and_tables(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = pathlib.Path(tmp.name)
        (d / "quests" / "tables").mkdir(parents=True)
        (d / "quests" / "01-a.json").write_text('{"icon": "m:a", "quests": [{"tasks": [{"item": "m:b", "count": 2}]}]}')
        (d / "quests" / "tables" / "t.json").write_text('{"rewards": [{"item": "minecraft:stone"}]}')
        self.assertEqual(quest_item_ids(d), ["m:a", "m:b", "minecraft:stone"])

    def test_unknown_item_line_is_parsed(self):
        # 2026-12-13: cookingforblockheads:fridge has an item model but no item; only the registry knows.
        line = "[16:30:44] [Server thread/INFO] [minecraft/MinecraftServer]: Unknown item 'cookingforblockheads:fridge'"
        self.assertEqual(unknown_item(line), "cookingforblockheads:fridge")

    def test_unknown_items_outside_the_questbook_do_not_fail(self):
        # a datapack function or KubeJS script can log "Unknown item" for its own ids
        self.assertEqual(quest_item_failures({"other:thing", "m:b"}, ["m:a", "m:b"]), ["m:b"])

    def test_other_lines_are_ignored(self):
        self.assertIsNone(unknown_item("[16:30:43] [Server thread/INFO] [minecraft/MinecraftServer]: No player was found"))


if __name__ == "__main__":
    unittest.main()

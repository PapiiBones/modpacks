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


class EntityCheck(unittest.TestCase):
    def test_quest_entity_ids_reads_kill_tasks(self):
        from boot_test import quest_entity_ids
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = pathlib.Path(tmp.name)
        (d / "quests").mkdir()
        (d / "quests" / "01-a.json").write_text(
            '{"quests": [{"tasks": [{"kill": "m:boss"}, {"kill": "minecraft:skeleton", "count": 10}, {"item": "m:x"}, {"kill":"m:tight"}, {"kill": "#m:tag"}]}]}')
        self.assertEqual(quest_entity_ids(d), ["m:boss", "m:tight", "minecraft:skeleton"])

    def test_unknown_entity_line_is_parsed(self):
        # the reply to "execute if entity @e[type=<id>,limit=1]" for an id no mod registers
        from boot_test import unknown_entity
        line = "[16:30:44] [Server thread/INFO] [minecraft/MinecraftServer]: Invalid or unknown entity type 'born_in_chaos_v1:lord_pumpkin'"
        self.assertEqual(unknown_entity(line), "born_in_chaos_v1:lord_pumpkin")

    def test_unknown_item_is_not_an_unknown_entity(self):
        from boot_test import unknown_entity
        self.assertIsNone(unknown_entity("[16:30:44] [Server thread/INFO] [minecraft/MinecraftServer]: Unknown item 'm:x'"))


class ConfigLoop(unittest.TestCase):
    # 2026-12-15: Evolved Mekanism's general.toml was "corrected" 2x per second forever: two Long values
    # declared with define(), which never accepts the Integer that TOML reads back.
    LINE = ("[16:42:00] [FileWatcher-1-thread-1/WARN] [ne.ne.fm.co.ConfigTracker/CONFIG]: Configuration file "
            "/srv/config/EvolvedMekanism/general.toml is not correct. Correcting")

    def test_a_file_corrected_again_and_again_is_a_loop(self):
        from boot_test import config_loops
        other = self.LINE.replace("EvolvedMekanism/general.toml", "create-common.toml")
        self.assertEqual(config_loops([self.LINE] * 6 + [other]), {"config/EvolvedMekanism/general.toml": 6})

    def test_paths_with_spaces_and_backslashes(self):
        from boot_test import config_loops
        win = self.LINE.replace("/srv/config/EvolvedMekanism/general.toml", "C:\\My Packs\\config\\foo.toml")
        self.assertEqual(config_loops([win] * 5), {"config/foo.toml": 5})

    def test_one_correction_on_first_boot_is_normal(self):
        from boot_test import config_loops
        self.assertEqual(config_loops([self.LINE, "unrelated", self.LINE]), {})


if __name__ == "__main__":
    unittest.main()

import json, pathlib, re, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from log_errors import data_error, load_known, split_errors

CONSOLE = "[16:26:11] [Worker-Main-3/ERROR] [minecraft/RecipeManager]: Parsing error loading recipe a:b: bad\n"
FILE = ("[27Dec2026 16:26:11.380] [Worker-Main-3/ERROR] [net.minecraft.world.item.crafting.RecipeManager/]: "
        "Parsing error loading recipe a:b: bad\n")


class DataErrors(unittest.TestCase):
    def test_console_and_file_formats(self):
        self.assertEqual(data_error(CONSOLE), "Parsing error loading recipe a:b: bad")
        self.assertEqual(data_error(FILE), "Parsing error loading recipe a:b: bad")

    def test_other_loggers_and_levels_do_not_count(self):
        self.assertIsNone(data_error(CONSOLE.replace("ERROR", "WARN")))
        self.assertIsNone(data_error(CONSOLE.replace("RecipeManager", "ItemStack")))
        self.assertIsNone(data_error("no log line\n"))

    def test_broken_loot_modifier_is_logged_as_a_warning(self):
        line = ("[16:26:11] [Server thread/WARN] [ne.ne.ne.co.lo.LootModifierManager/]: Could not decode "
                "GlobalLootModifier with json id mynethersdelight:add_loot_bastion_treasure - error: No key table\n")
        self.assertTrue(data_error(line).startswith("Could not decode GlobalLootModifier"))
        self.assertIsNone(data_error(line.replace("Could not decode GlobalLootModifier", "Something else")))

    def test_new_known_and_gone(self):
        known = [(re.compile(m), {"match": m, "why": "x"}) for m in ("recipe a:", "recipe z:")]
        new, gone = split_errors(["recipe a:b", "recipe c:d", "recipe c:d"], known)
        self.assertEqual(new, ["recipe c:d"])
        self.assertEqual([e["match"] for e in gone], ["recipe z:"])

    def test_entry_needs_a_why(self):
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / "known_errors.json"
            f.write_text(json.dumps({"errors": [{"match": "x"}]}))
            with self.assertRaises(ValueError):
                load_known(f)
            self.assertEqual(load_known(pathlib.Path(d) / "none.json"), [])


if __name__ == "__main__":
    unittest.main()

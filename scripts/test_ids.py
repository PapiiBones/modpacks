"""Tests for ids.scan_zip, the jar scanner behind boot_test's quest id check.

Run: python3 -m unittest discover -s scripts -p 'test_*.py'
"""
import io, json, unittest, zipfile

from ids import scan_zip


def jar(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, body in files.items():
            z.writestr(name, body)
    return zipfile.ZipFile(io.BytesIO(buf.getvalue()))


def items(files):
    known = {"item": set(), "entity": set(), "advancement": set(), "recipe": set()}
    scan_zip(jar(files), known)
    return known["item"]


class ItemIds(unittest.TestCase):
    def test_item_model_is_an_item(self):
        self.assertIn("m:gear", items({"assets/m/models/item/gear.json": "{}"}))

    def test_block_lang_key_alone_is_not_an_item(self):
        # 2026-12-13: forbidden_arcanus:hephaestus_forge and mynethersdelight:nether_stove passed the
        # check on their block. lang key, but the items are hephaestus_forge_tier_1..5 and
        # nether_bricks_stove; "/give" said "Unknown item" and the quests could never complete.
        found = items({
            "assets/m/lang/en_us.json": json.dumps({"block.m.forge": "Forge", "item.m.forge_tier_1": "Forge"}),
            "assets/m/models/block/forge.json": "{}",
            "assets/m/models/item/forge_tier_1.json": "{}",
        })
        self.assertNotIn("m:forge", found)
        self.assertIn("m:forge_tier_1", found)

    def test_block_lang_key_with_a_blockstate_is_an_item(self):
        # a block item with no item model (built-in renderer) is still an item
        found = items({"assets/m/lang/en_us.json": json.dumps({"block.m.tank": "Tank"}),
                       "assets/m/blockstates/tank.json": "{}"})
        self.assertIn("m:tank", found)

    def test_item_lang_key_is_an_item(self):
        self.assertIn("m:dust", items({"assets/m/lang/en_us.json": json.dumps({"item.m.dust": "Dust"})}))


if __name__ == "__main__":
    unittest.main()

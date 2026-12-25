"""Tests for validate.check_size, the pack size cap (decided 2026-12-12).

Run: python3 -m unittest discover -s scripts -p 'test_*.py'
"""
import unittest

from validate import check_size

MB = 1024 * 1024


def pack(*mods):
    return {"mods": [dict(slug=s, **extra) for s, extra in mods]}


class SizeCap(unittest.TestCase):
    def test_small_pack_passes(self):
        self.assertEqual(check_size(pack(("a", {})), {"a": {"size": 5 * MB}}), [])

    def test_big_jar_without_reason_fails(self):
        errs = check_size(pack(("goety", {})), {"goety": {"size": 99 * MB}})
        self.assertEqual(len(errs), 1)
        self.assertIn("goety", errs[0])

    def test_big_jar_with_reason_passes(self):
        p = pack(("goety", {"size_reason": "the whole necromancy branch"}))
        self.assertEqual(check_size(p, {"goety": {"size": 99 * MB}}), [])

    def test_exactly_40_mb_passes(self):
        self.assertEqual(check_size(pack(("a", {})), {"a": {"size": 40 * MB}}), [])

    def test_more_than_350_mods_fails(self):
        p = pack(*[(f"m{i}", {}) for i in range(351)])
        self.assertEqual(len(check_size(p, {})), 1)

    def test_350_mods_passes(self):
        p = pack(*[(f"m{i}", {}) for i in range(350)])
        self.assertEqual(check_size(p, {}), [])

    def test_unknown_size_is_not_an_error(self):
        # modids.json fills in on the next export; validate.py must not fail before that.
        self.assertEqual(check_size(pack(("a", {})), {"a": {}}), [])


class BiomeTasks(unittest.TestCase):
    def test_biome_task_must_be_located(self):
        import contextlib, io, json, pathlib, tempfile
        from validate import check_locate
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            pd = pathlib.Path(d)
            (pd / "quests").mkdir()
            (pd / "modids.json").write_text(json.dumps({"a": {"provides": {"a": "1"}}}))
            (pd / "quests" / "01-x.json").write_text('{"tasks": [{"biome": "a:cave"}]}')
            (pd / "locate.json").write_text('{"minecraft:overworld": []}')
            self.assertEqual(len(check_locate(pd)), 1)
            (pd / "locate.json").write_text('{"minecraft:overworld": ["biome:a:cave"]}')
            self.assertEqual(check_locate(pd), [])


class OptionFields(unittest.TestCase):
    def test_default_or_description_without_optional_fails(self):
        # pw_toml only writes [option] for optional mods; these would be silently dropped
        from validate import option_errors
        self.assertEqual(option_errors({"slug": "x", "default": False}), ["x: default/description need \"optional\": true"])
        self.assertEqual(option_errors({"slug": "x", "optional": True, "default": False, "description": "d"}), [])
        self.assertEqual(option_errors({"slug": "x"}), [])


if __name__ == "__main__":
    unittest.main()


from validate import EYE, facing_to_rotation


class FacingToRotation(unittest.TestCase):
    """`tp @p ... facing ...` does not turn the tour's spectator (2026-12-19 kitchen deck, 2026-12-20
    ladder decks: each kept the previous stop's yaw). validate.py rewrites it as explicit yaw/pitch."""

    def rot(self, cmd):
        out = facing_to_rotation(cmd)
        self.assertIsNotNone(out)
        self.assertNotIn("facing", out)
        yaw, pitch = map(float, out.split()[-2:])
        return yaw, pitch

    def test_absolute_south_east(self):
        yaw, pitch = self.rot(f"execute in minecraft:overworld run tp @p 0 {10 - EYE} 0 facing 10 10 10")
        self.assertAlmostEqual(yaw, -45.0, places=1)
        self.assertAlmostEqual(pitch, 0.0, places=1)

    def test_absolute_straight_south_looking_down(self):
        yaw, pitch = self.rot(f"run tp @p 5.5 {305 - EYE} -7.5 facing 5.5 301 0.5")
        self.assertAlmostEqual(yaw, 0.0, places=1)
        self.assertAlmostEqual(pitch, 26.6, places=1)  # 4 down over 8 across

    def test_relative_both_sides(self):
        yaw, pitch = self.rot("execute at @p run tp @p ~ ~45 ~ facing ~70 ~ ~70")
        self.assertAlmostEqual(yaw, -45.0, places=1)
        self.assertGreater(pitch, 0)  # looking down

    def test_placeholder_target_is_the_anchor(self):
        yaw, _ = self.rot("execute positioned {tx} {ty} {tz} run tp @p ~-35 ~12 ~-35 facing {tx} {ty} {tz}")
        self.assertAlmostEqual(yaw, -45.0, places=1)

    def test_placeholder_target_with_numeric_height(self):
        _, pitch = self.rot("execute positioned {x} 190 {z} run tp @p ~-30 ~10 ~-30 facing {x} 190 {z}")
        _, lower = self.rot("execute positioned {x} 190 {z} run tp @p ~-30 ~10 ~-30 facing {x} 175 {z}")
        self.assertGreater(lower, pitch)

    def test_north_west_is_positive_yaw(self):
        yaw, _ = self.rot(f"run tp @p 10 {0 - EYE} 10 facing 0 0 0")
        self.assertAlmostEqual(yaw, 135.0, places=1)

    def test_no_facing_is_left_alone(self):
        self.assertIsNone(facing_to_rotation("run tp @p 1 2 3 0 24"))

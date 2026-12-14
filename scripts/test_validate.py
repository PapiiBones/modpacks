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


class OptionFields(unittest.TestCase):
    def test_default_or_description_without_optional_fails(self):
        # pw_toml only writes [option] for optional mods; these would be silently dropped
        from validate import option_errors
        self.assertEqual(option_errors({"slug": "x", "default": False}), ["x: default/description need \"optional\": true"])
        self.assertEqual(option_errors({"slug": "x", "optional": True, "default": False, "description": "d"}), [])
        self.assertEqual(option_errors({"slug": "x"}), [])


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Tests for modtoml.in_range (the exporter's mods.toml version-range check)."""
import unittest

from modtoml import in_range


class InRange(unittest.TestCase):
    def test_hyphen_segments_compare_separately(self):
        # 2026-12-16: MmmMmmMmmMmm needs moonlight [1.21-3.2.3,); the pack has 1.21.1-3.9.6.
        # Maven compares "1.21" with "1.21.1" before the part after the hyphen.
        self.assertIs(in_range("1.21.1-3.9.6", "[1.21-3.2.3,)"), True)
        self.assertIs(in_range("1.21-3.1.0", "[1.21-3.2.3,)"), False)
        self.assertIs(in_range("1.20.1-9.9.9", "[1.21-3.2.3,)"), False)

    def test_plain_ranges_unchanged(self):
        self.assertIs(in_range("0.8.13", "[0.8.14,)"), False)
        self.assertIs(in_range("0.8.14", "[0.8.14,)"), True)
        self.assertIs(in_range("13.0.12", "[13.0.8,)"), True)
        self.assertIs(in_range("1.1.28", "[1.1.20,1.2.0)"), True)
        self.assertIs(in_range("1.21.1", "[1.21.1]"), True)
        self.assertIs(in_range("2.0", "(,1.0]"), False)

    def test_prerelease_qualifiers_sort_below_release(self):
        # Maven: alpha < beta < milestone < rc < snapshot < release. "1.0-beta" used to sort above "1.0"
        # because the longer list won (2026-12-18).
        self.assertIs(in_range("1.0-beta", "[1.0,)"), False)
        self.assertIs(in_range("1.0-rc1", "[1.0,)"), False)
        self.assertIs(in_range("1.0-SNAPSHOT", "[1.0,)"), False)
        self.assertIs(in_range("1.0-beta.2", "[1.0-beta.1,)"), True)
        self.assertIs(in_range("1.0-rc1", "[1.0-beta,)"), True)
        self.assertIs(in_range("1.0-alpha", "[1.0-beta,)"), False)
        self.assertIs(in_range("1.0", "[1.0-rc1,)"), True)
        self.assertIs(in_range("0.9", "[1.0-alpha,)"), False)
        # a numeric part after the hyphen is not a qualifier and still sorts above the bare version
        self.assertIs(in_range("1.0-1", "(1.0,)"), True)

    def test_qualifier_with_build_metadata(self):
        # code review 2026-12-18: "beta.3+mc1.21.1" fell through to the text branch and sorted above the release
        self.assertIs(in_range("2.0.0-beta.3+mc1.21.1", "[2.0.0,)"), False)
        self.assertIs(in_range("2.0.0-rc1+build.5", "[2.0.0,)"), False)
        self.assertIs(in_range("2.0.0-beta.2.1", "[2.0.0,)"), False)

    def test_build_tags_are_not_qualifiers(self):
        # "b45" is a loader build number, not beta 45; "final", "ga" and "release" equal the bare version
        self.assertIs(in_range("1.21.1-b45", "[1.21.1,)"), True)
        self.assertIs(in_range("1.0-final", "(1.0,)"), False)
        self.assertIs(in_range("1.0-final", "[1.0,)"), True)


if __name__ == "__main__":
    unittest.main()

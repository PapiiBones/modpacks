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


if __name__ == "__main__":
    unittest.main()

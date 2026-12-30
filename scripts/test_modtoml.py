#!/usr/bin/env python3
"""Tests for modtoml: in_range, and the exporter's mods.toml check of the NeoForge version."""
import contextlib, io, json, pathlib, tempfile, unittest, zipfile

from modtoml import check, in_range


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


def jar(toml, inner=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("META-INF/neoforge.mods.toml", toml)
        if inner:
            z.writestr("META-INF/jarjar/metadata.json", json.dumps({"jars": [{"path": "META-INF/jarjar/in.jar"}]}))
            z.writestr("META-INF/jarjar/in.jar", inner)
    return buf.getvalue()


def toml(mod, dep, rng, kind="required"):
    return (f'modLoader="javafml"\n[[mods]]\nmodId="{mod}"\nversion="1.0"\n'
            f'[[dependencies.{mod}]]\nmodId="{dep}"\ntype="{kind}"\nversionRange="{rng}"\n')


class LoaderRange(unittest.TestCase):
    """2026-12-25: Create Deco 2.2.0 needs NeoForge 21.1.268, the pack pins 21.1.265. The export passed and
    the game refused to start."""

    def errors(self, data, cache=None):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            pack_dir = pathlib.Path(d) / "packs" / "p"
            pack_dir.mkdir(parents=True)
            if cache is not None:
                (pack_dir / "modids.json").write_text(json.dumps(cache))
            pack = {"minecraft": "1.21.1", "loader": "neoforge", "loader_version": "21.1.265",
                    "mods": [{"slug": "deco", "side": "both"}]}
            lock = {"deco": {"filename": "deco.jar", "url": "https://example.invalid/deco.jar"}}
            return check(pack_dir, pack, lock, lambda url, raw=False: data)

    def test_newer_loader_required_fails(self):
        errs = self.errors(jar(toml("deco", "neoforge", "[21.1.268,)")))
        self.assertEqual(len(errs), 1)
        self.assertIn("21.1.268", errs[0])
        self.assertIn("21.1.265", errs[0])

    def test_satisfied_optional_and_any_ranges(self):
        self.assertEqual(self.errors(jar(toml("deco", "neoforge", "[21.1.1,21.2)"))), [])
        self.assertEqual(self.errors(jar(toml("deco", "neoforge", "[21.1.268,)", "optional"))), [])
        self.assertEqual(self.errors(jar(toml("deco", "neoforge", "[*,)"))), [])
        # sloppy but harmless: cucumber, malum, iris and 14 others say this and load on 1.21.1
        self.assertEqual(self.errors(jar(toml("deco", "minecraft", "[1.21,1.21.1)"))), [])

    def test_embedded_jar_counts(self):
        inner = jar(toml("lib", "neoforge", "[21.1.268,)"))
        self.assertEqual(len(self.errors(jar(toml("deco", "neoforge", "[21.1.1,)"), inner))), 1)

    def test_only_the_embedded_copy_that_loads_counts(self):
        # NeoForge loads the highest version of a library that several jars embed; an older copy's range is moot
        old = jar(toml("lib", "neoforge", "[21.0,21.1)"))
        new = jar(toml("lib", "neoforge", "[21.1,)").replace('version="1.0"', 'version="1.2"'))
        a, b = jar(toml("a", "neoforge", "[21.1,)"), old), jar(toml("b", "neoforge", "[21.1,)"), new)
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            pack_dir = pathlib.Path(d) / "packs" / "p"
            pack_dir.mkdir(parents=True)
            pack = {"minecraft": "1.21.1", "loader": "neoforge", "loader_version": "21.1.265",
                    "mods": [{"slug": "a", "side": "both"}, {"slug": "b", "side": "both"}]}
            lock = {s: {"filename": f"{s}.jar", "url": s} for s in "ab"}
            self.assertEqual(check(pack_dir, pack, lock, lambda url, raw=False: {"a": a, "b": b}[url]), [])

    def test_missing_mod_loader_line_fails(self):
        # 2026-12-28: Structory Towers 1.0.17 lost the modLoader line; NeoForge calls it "not a valid mod file" and stops
        errs = self.errors(jar(toml("deco", "neoforge", "[21.1.1,)").replace('modLoader="javafml"\n', "")))
        self.assertEqual(len(errs), 1)
        self.assertIn("modLoader", errs[0])

    def test_cache_written_before_this_check_is_read_again(self):
        old = {"deco": {"filename": "deco.jar", "provides": {"deco": "1.0"}, "requires": {}, "incompatible": {},
                        "ranges": {}, "size": 1}}
        self.assertEqual(len(self.errors(jar(toml("deco", "neoforge", "[21.1.268,)")), old)), 1)


if __name__ == "__main__":
    unittest.main()

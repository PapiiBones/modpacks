"""Tests for export_packwiz.pick, the 48 h quarantine on new builds.

Run: python3 -m unittest discover -s scripts -p 'test_*.py'
"""
import datetime, pathlib, tempfile, unittest

from export_packwiz import pick, stage_dir, swap_in

NOW = datetime.datetime(2026, 12, 12, 16, 0, tzinfo=datetime.timezone.utc)


def mr(name, published, kind="release"):
    """A Modrinth version record."""
    return {"version_number": name, "date_published": published, "version_type": kind}


def cf(name, uploaded, kind="release"):
    """A cfwidget file record."""
    return {"display": name, "uploaded_at": uploaded, "type": kind}


class Quarantine(unittest.TestCase):
    def test_modrinth_build_under_48h_is_held(self):
        vs = [mr("1.0", "2026-11-01T00:00:00Z"), mr("1.1", "2026-12-11T05:26:00Z")]
        v, held = pick(vs, quarantine=True, now=NOW)
        self.assertEqual((v["version_number"], held["version_number"]), ("1.0", "1.1"))

    def test_curseforge_file_under_48h_is_held(self):
        # 2026-12-12: Mekanism Elements 3.0.30 (uploaded 2026-12-10 22:17) slipped past the hold.
        fs = [cf("3.0.19", "2026-10-18T10:00:00Z"), cf("3.0.30", "2026-12-10T22:17:00Z")]
        f, held = pick(fs, quarantine=True, now=NOW)
        self.assertEqual((f["display"], held["display"]), ("3.0.19", "3.0.30"))

    def test_curseforge_file_over_48h_is_taken(self):
        fs = [cf("3.0.19", "2026-10-18T10:00:00Z"), cf("3.0.30", "2026-12-10T15:59:00Z")]
        f, held = pick(fs, quarantine=True, now=NOW)
        self.assertEqual((f["display"], held), ("3.0.30", None))

    def test_curseforge_beta_loses_to_release(self):
        fs = [cf("1.0", "2026-10-01T00:00:00Z"), cf("1.1-beta", "2026-11-01T00:00:00Z", "beta")]
        f, _ = pick(fs, now=NOW)
        self.assertEqual(f["display"], "1.0")

    def test_only_build_is_never_held(self):
        fs = [cf("1.0", "2026-12-12T10:00:00Z")]
        f, held = pick(fs, quarantine=True, now=NOW)
        self.assertEqual((f["display"], held), ("1.0", None))


class Staging(unittest.TestCase):
    """2026-12-12: an export running while the client tour read packwiz/ deleted a
    .pw.toml mid-read. The exporter now writes into a staged copy and swaps it in."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(tmp.name)
        self.out = self.tmp / "packwiz"
        (self.out / "mods").mkdir(parents=True)
        (self.out / "mods" / "a.pw.toml").write_text("old")

    def test_stage_is_a_copy_and_leaves_the_live_dir_alone(self):
        stage = stage_dir(self.out)
        self.assertEqual((stage / "mods" / "a.pw.toml").read_text(), "old")
        (stage / "mods" / "a.pw.toml").unlink()
        self.assertTrue((self.out / "mods" / "a.pw.toml").exists())

    def test_swap_in_replaces_the_live_dir_and_cleans_up(self):
        stage = stage_dir(self.out)
        (stage / "mods" / "a.pw.toml").unlink()
        (stage / "mods" / "b.pw.toml").write_text("new")
        swap_in(stage, self.out)
        self.assertEqual(sorted(p.name for p in (self.out / "mods").iterdir()), ["b.pw.toml"])
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["packwiz"])

    def test_stale_stage_from_a_crashed_run_is_discarded(self):
        crashed = stage_dir(self.out)
        (crashed / "mods" / "junk.pw.toml").write_text("half")
        stage = stage_dir(self.out)
        self.assertFalse((stage / "mods" / "junk.pw.toml").exists())

    def test_pack_moved_aside_by_a_crashed_swap_is_restored(self):
        # killed between the two renames in swap_in: packwiz/ is gone, .packwiz.old holds the last pack
        self.out.rename(self.tmp / ".packwiz.old")
        stage = stage_dir(self.out)
        self.assertEqual((stage / "mods" / "a.pw.toml").read_text(), "old")
        self.assertTrue((self.out / "mods" / "a.pw.toml").exists())


if __name__ == "__main__":
    unittest.main()


class PwToml(unittest.TestCase):
    META = {"title": "Distant Horizons", "filename": "dh.jar", "url": "https://x/dh.jar",
            "hash-format": "sha512", "hash": "ab", "update": "[update.modrinth]\nmod-id = \"x\"\nversion = \"y\"\n"}

    def test_plain_mod_has_no_option_block(self):
        from export_packwiz import pw_toml
        body = pw_toml({"slug": "dh", "side": "client"}, self.META)
        self.assertNotIn("[option]", body)

    def test_optional_mod_is_off_by_default(self):
        # 2026-12-12 decision: Distant Horizons ships optional and off by default.
        from export_packwiz import pw_toml
        body = pw_toml({"slug": "dh", "side": "client", "optional": True,
                        "description": "Far terrain LODs"}, self.META)
        self.assertIn('[option]\noptional = true\ndefault = false\ndescription = "Far terrain LODs"\n', body)

    def test_optional_mod_can_default_on(self):
        from export_packwiz import pw_toml
        body = pw_toml({"slug": "dh", "side": "client", "optional": True, "default": True}, self.META)
        self.assertIn("[option]\noptional = true\ndefault = true\n", body)

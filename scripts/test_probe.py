"""Tests for the structure probe's column choice (client_shots.pick_top).

Run: python3 -m unittest discover -s scripts -p 'test_*.py'

Each test builds a fake world as a set of solid (x, y, z) blocks, so the probe's
scoring can be checked without a server or a 40-minute tour.
"""
import unittest

from client_shots import pick_top


def world(*parts):
    """Union of block sets; a fake world's is_solid is membership."""
    solid = set().union(*parts)
    return lambda x, y, z: (x, y, z) in solid


def mountain(x, z, top):
    """A solid column from bedrock (y 0) up to top."""
    return {(x, y, z) for y in range(0, top + 1)}


def floating_building(x, z, top, depth=12):
    """A solid slab of `depth` blocks hanging in the sky, open air under it."""
    return {(x, y, z) for y in range(top - depth + 1, top + 1)}


def lone_block(x, z, y):
    return {(x, y, z)}


class PickTop(unittest.TestCase):
    def test_floating_building_beats_a_taller_mountain(self):
        # The 2026-12-11 miss: the probe aimed Sky Village at a mountain top at Y 143.
        cols = [(0, 160, 0), (8, 140, 0)]
        is_solid = world(mountain(0, 0, 160), floating_building(8, 0, 140))
        self.assertEqual(pick_top(cols, is_solid), (8, 140, 0))

    def test_solid_building_beats_a_higher_lone_block(self):
        # The 2026-12-10 miss: a single stray block won because it was highest.
        cols = [(0, 200, 0), (8, 150, 0)]
        is_solid = world(lone_block(0, 0, 200), floating_building(8, 0, 150))
        self.assertEqual(pick_top(cols, is_solid), (8, 150, 0))

    def test_lone_floating_block_loses_to_a_mountain(self):
        # The 2026-12-11 re-shoot: a lone floating block (1/4 solid) won only because it "floats".
        # A stray block is not a structure, so a mountain is the better camera target.
        cols = [(0, 249, 0), (8, 143, 0)]
        is_solid = world(lone_block(0, 0, 249), mountain(8, 0, 143))
        self.assertEqual(pick_top(cols, is_solid), (8, 143, 0))

    def test_only_the_highest_candidates_are_scored(self):
        cols = [(0, 100, 0), (8, 90, 0), (16, 80, 0)]
        is_solid = world(mountain(0, 0, 100), mountain(8, 0, 90), floating_building(16, 0, 80))
        self.assertEqual(pick_top(cols, is_solid, candidates=2), (0, 100, 0))

    def test_no_columns_gives_none(self):
        self.assertIsNone(pick_top([], world()))


class ClientMods(unittest.TestCase):
    def test_optional_mod_off_by_default_is_not_installed(self):
        # 0.50.0: Distant Horizons ships off; the tour must look like a default install
        from client_shots import installs_by_default
        self.assertFalse(installs_by_default({"side": "client", "option": {"optional": True, "default": False}}))
        self.assertTrue(installs_by_default({"side": "client", "option": {"optional": True, "default": True}}))
        self.assertTrue(installs_by_default({"side": "both"}))
        self.assertFalse(installs_by_default({"side": "server"}))


class ProcStop(unittest.TestCase):
    def test_stop_kills_the_whole_process_group(self):
        # 2026-12-14: cli.stop() killed the portablemc wrapper and left its Minecraft JVM running
        import os, pathlib, time
        from client_shots import Proc
        pr = Proc(["bash", "-c", "sleep 300 & echo child $!; wait"], pathlib.Path("."))
        self.assertIsNotNone(pr.wait_for(r"child (\d+)", 10))
        child = int(next(l for l in pr.lines if l.startswith("child")).split()[1])
        pr.stop()
        time.sleep(0.5)
        stat = pathlib.Path(f"/proc/{child}/stat")
        state = stat.read_text().split()[2] if stat.exists() else "gone"
        self.assertIn(state, ("gone", "Z"))  # a zombie is dead, just not reaped yet


class BlankFrame(unittest.TestCase):
    """2026-12-14: two empty-sky frames passed the settle check and were saved as the jungle fortress."""

    def test_threshold(self):
        from client_shots import looks_blank, BLANK_EDGE
        self.assertTrue(looks_blank(0.0019))    # a plain sky gradient
        self.assertTrue(looks_blank(0.0004))    # 12-12 snow: fog, nothing drawn below the title
        self.assertFalse(looks_blank(0.0137))   # 12-13 sandstorm, the flattest real shot so far
        self.assertFalse(looks_blank(None))     # no measurement: keep the shot
        self.assertLess(0.0019, BLANK_EDGE)

    @unittest.skipUnless(__import__("shutil").which("convert"), "needs ImageMagick")
    def test_edge_mean_of_real_frames(self):
        import pathlib, subprocess, tempfile
        from client_shots import edge_mean, looks_blank
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        sky = pathlib.Path(tmp.name) / "sky.jpg"
        subprocess.run(["convert", "-size", "1280x720", "gradient:#7ba4ff-#c0d8ff", str(sky)], check=True)
        self.assertTrue(looks_blank(edge_mean(sky)))
        # a sky with a minimap and a title in the top band is still blank: only the lower 60% is measured
        hud = pathlib.Path(tmp.name) / "hud.jpg"
        subprocess.run(["convert", str(sky), "-fill", "black", "-draw", "rectangle 10,10 200,200",
                        "-draw", "rectangle 500,220 780,260", str(hud)], check=True)
        self.assertTrue(looks_blank(edge_mean(hud)))
        busy = pathlib.Path(tmp.name) / "busy.jpg"
        subprocess.run(["convert", "-size", "1280x720", "pattern:checkerboard", str(busy)], check=True)
        self.assertFalse(looks_blank(edge_mean(busy)))
        self.assertIsNone(edge_mean(pathlib.Path(tmp.name) / "missing.jpg"))


class ForceloadTarget(unittest.TestCase):
    def test_probed_stop_loads_the_chunk_it_teleports_to(self):
        # 2026-12-15 review: forceload used the /locate point while the teleport used the probe's {tx} {tz},
        # up to 48 blocks (and probe_offset) away, often in another chunk: the 2026-12-07 unloaded-chunk hang
        from client_shots import forceload_xz
        self.assertEqual(forceload_xz(100, 200, (179, 70, 294)), (179, 294))
        self.assertEqual(forceload_xz(100, 200, None), (100, 200))


if __name__ == "__main__":
    unittest.main()

import io, json, pathlib, shutil, subprocess, sys, tempfile, unittest, zipfile

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from link_check import Klass, broken_links, check_dir, newest_nested


def k(name, parents=(), members=(), refs=()):
    return Klass(name, list(parents), set(members), set(refs))


CALL = ("mekanism/Ejector", "setCanTankEject", "(LPredicate;)V")


class BrokenLinks(unittest.TestCase):
    def addon(self, *refs):
        return [k("addon/Tile", refs=refs)]

    def test_changed_signature_is_found(self):
        jars = {"mek.jar": [k("mekanism/Ejector", members=[("setCanTankEject", "(LIntPredicate;)V")])],
                "addon.jar": self.addon(CALL)}
        self.assertEqual(broken_links(jars),
                         ["addon.jar: mekanism/Ejector.setCanTankEject (LPredicate;)V (used by addon/Tile)"])

    def test_declared_and_inherited_are_fine(self):
        base = k("mekanism/Base", members=[CALL[1:]])
        jars = {"mek.jar": [base, k("mekanism/Ejector", ["mekanism/Base"])], "addon.jar": self.addon(CALL)}
        self.assertEqual(broken_links(jars), [])

    def test_unknown_ancestor_missing_class_and_other_packages_are_not_reported(self):
        jars = {"mek.jar": [k("mekanism/Ejector", ["net/minecraft/Block"])],
                "addon.jar": self.addon(CALL, ("mekanism/Gone", "a", "()V"), ("other/Mod", "a", "()V"))}
        self.assertEqual(broken_links(jars), [])

    def test_data_generators_are_not_reported(self):
        # They only run in the add-on author's workshop, never in the game.
        jars = {"mek.jar": [k("mekanism/Ejector")], "addon.jar": [k("addon/datagen/Recipes", refs=[CALL])]}
        self.assertEqual(broken_links(jars), [])

    def test_only_the_newest_bundled_copy_counts(self):
        # Ars Elemancy bundles Sauce 0.0.29, Ars Elemental 0.0.61: NeoForge loads only the newer one.
        def jar(version):
            b = io.BytesIO()
            with zipfile.ZipFile(b, "w") as z:
                z.writestr("META-INF/jarjar/metadata.json", json.dumps({"jars": [{
                    "identifier": {"group": "g", "artifact": "sauce"}, "path": "META-INF/jarjar/sauce.jar",
                    "version": {"range": "[0,)", "artifactVersion": version}}]}))
            b.seek(0)
            return b
        self.assertEqual(newest_nested({"elemancy.jar": jar("1.21.1-0.0.29.73"), "elemental.jar": jar("1.21.1-0.0.61.100")}),
                         {("g", "sauce"): ("elemental.jar", "META-INF/jarjar/sauce.jar")})

    @unittest.skipUnless(shutil.which("javac"), "needs javac")
    def test_real_class_files(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "mekanism").mkdir()
            (d / "addon").mkdir()
            old, new = "public void eject(String s) {}", "public void eject(Object o, long n) {}"
            (d / "addon/Tile.java").write_text("package addon; class Tile { { new mekanism.Ejector().eject(\"\"); } }")
            (d / "mods").mkdir()
            for body, src in ((old, "addon/Tile"), (new, "mekanism/Ejector")):
                (d / "mekanism/Ejector.java").write_text(f"package mekanism; public class Ejector {{ long x = 5L; {body} }}")
                subprocess.run(["javac", "mekanism/Ejector.java", "addon/Tile.java"][:3 if body == old else 2],
                               cwd=d, check=True, capture_output=True)
                with zipfile.ZipFile(d / "mods" / (src.split("/")[0] + ".jar"), "w") as z:
                    z.write(d / f"{src}.class", f"{src}.class")
            self.assertEqual(check_dir(d / "mods"),
                             ["addon.jar: mekanism/Ejector.eject (Ljava/lang/String;)V (used by addon/Tile)"])


if __name__ == "__main__":
    unittest.main()

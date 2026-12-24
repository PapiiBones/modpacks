"""Tests for client_shots.missing_tools: the tour checks its outside programs before it starts the
server, so a fresh container without portablemc fails in a second, not after 40 minutes of probing
(2026-12-20; the same gap hit 2026-12-14)."""
import unittest

from client_shots import TOOLS, missing_tools


class MissingTools(unittest.TestCase):
    def test_all_present(self):
        self.assertEqual(missing_tools(lambda name: f"/usr/bin/{name}"), [])

    def test_portablemc_missing_names_the_install_command(self):
        got = missing_tools(lambda name: None if name == "portablemc" else f"/usr/bin/{name}")
        self.assertEqual(len(got), 1)
        self.assertIn("portablemc", got[0])
        self.assertIn("pip install portablemc", got[0])

    def test_every_tool_is_checked(self):
        self.assertEqual(len(missing_tools(lambda name: None)), len(TOOLS))
        self.assertTrue({"portablemc", "Xvfb", "convert", "java"} <= set(TOOLS))


if __name__ == "__main__":
    unittest.main()

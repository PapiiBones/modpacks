"""Tests for boot_test's live item registry check.

Run: python3 -m unittest discover -s scripts -p 'test_*.py'
"""
import contextlib, io, json, pathlib, tempfile, time, unittest, zipfile

from boot_test import broken_borrowed_icons, Deadline, LocateQueue, kubejs_check, missing_quest_ids, quest_item_failures, quest_item_ids, unknown_item

SPRINT = "[Server thread/INFO]: Sprint completed with 900 ticks per second, or 1.1 ms per tick"


class RegistryCheck(unittest.TestCase):
    def test_quest_item_ids_reads_items_icons_and_tables(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = pathlib.Path(tmp.name)
        (d / "quests" / "tables").mkdir(parents=True)
        (d / "quests" / "01-a.json").write_text('{"icon": "m:a", "quests": [{"tasks": [{"item": "m:b", "count": 2}]}]}')
        (d / "quests" / "tables" / "t.json").write_text('{"rewards": [{"item": "minecraft:stone"}]}')
        self.assertEqual(quest_item_ids(d), ["m:a", "m:b", "minecraft:stone"])

    def test_advancements_from_the_packs_own_datapack_count(self):
        # 2026-12-29: bones:ride_moose lives in overrides/, not in a jar
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            (d / "quests").mkdir()
            (d / "mods").mkdir()
            (d / "quests" / "01-a.json").write_text('{"advancement": "bones:ride_moose"}, {"advancement": "bones:typo"}')
            adv = d / "overrides/config/paxi/datapacks/p/data/bones/advancement"
            adv.mkdir(parents=True)
            (adv / "ride_moose.json").write_text("{}")
            self.assertEqual(missing_quest_ids(d, d / "mods"), ["advancement bones:typo"])

    def test_unknown_item_line_is_parsed(self):
        # 2026-12-13: cookingforblockheads:fridge has an item model but no item; only the registry knows.
        line = "[16:30:44] [Server thread/INFO] [minecraft/MinecraftServer]: Unknown item 'cookingforblockheads:fridge'"
        self.assertEqual(unknown_item(line), "cookingforblockheads:fridge")

    def test_unknown_items_outside_the_questbook_do_not_fail(self):
        # a datapack function or KubeJS script can log "Unknown item" for its own ids
        self.assertEqual(quest_item_failures({"other:thing", "m:b"}, ["m:a", "m:b"]), ["m:b"])

    def test_other_lines_are_ignored(self):
        self.assertIsNone(unknown_item("[16:30:43] [Server thread/INFO] [minecraft/MinecraftServer]: No player was found"))


class BorrowedIcon(unittest.TestCase):
    def check(self, models, quest):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "quests").mkdir()
            (d / "mods").mkdir()
            (d / "quests/01-a.json").write_text(json.dumps({"quests": [dict(quest, key="q")]}))
            with zipfile.ZipFile(d / "mods/occ.jar", "w") as z:
                z.writestr("data/occ/advancement/bind.json", json.dumps({"display": {"icon": {"id": "occ:dummy"}}}))
                for name, body in models.items():
                    z.writestr(f"assets/occ/models/{name}.json", json.dumps(body))
            return broken_borrowed_icons(d, d / "mods")

    DUMMY = {"item/dummy": {"parent": "occ:item/gone"}}
    QUEST = {"tasks": [{"advancement": "occ:bind"}]}

    def test_icon_without_a_model_is_found(self):
        # 2027-01-02: four Occultism quests showed the black-and-purple square
        self.assertEqual(self.check(self.DUMMY, self.QUEST), ["01-a/q: occ:bind shows occ:dummy"])

    def test_own_icon_and_working_model_are_fine(self):
        self.assertEqual(self.check(self.DUMMY, dict(self.QUEST, icon="occ:book")), [])
        self.assertEqual(self.check(dict(self.DUMMY, **{"item/gone": {}}), self.QUEST), [])


class FreshWorld(unittest.TestCase):
    def test_a_boot_never_reuses_the_last_runs_world(self):
        # 2026-12-26: a --no-locate run left a random-seed world; the next run pinned level-seed but loaded that world,
        # so every /locate distance was measured in the wrong one.
        from boot_test import fresh_world
        with tempfile.TemporaryDirectory() as d:
            work = pathlib.Path(d)
            (work / "world").mkdir()
            (work / "world" / "level.dat").write_text("another seed")
            props = work / "server.properties"
            props.write_text("level-seed=old\nmax-players=1\n")
            fresh_world(work, props, "bones")
            self.assertFalse((work / "world").exists())
            self.assertEqual(props.read_text(), "max-players=1\nlevel-seed=bones\n")
            fresh_world(work, props, None)
            self.assertEqual(props.read_text(), "max-players=1\n")


class EntityCheck(unittest.TestCase):
    def test_quest_entity_ids_reads_kill_tasks(self):
        from boot_test import quest_entity_ids
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = pathlib.Path(tmp.name)
        (d / "quests").mkdir()
        (d / "quests" / "01-a.json").write_text(
            '{"quests": [{"tasks": [{"kill": "m:boss"}, {"kill": "minecraft:skeleton", "count": 10}, {"item": "m:x"}, {"kill":"m:tight"}, {"kill": "#m:tag"}]}]}')
        self.assertEqual(quest_entity_ids(d), ["m:boss", "m:tight", "minecraft:skeleton"])

    def test_unknown_entity_line_is_parsed(self):
        # the reply to "execute if entity @e[type=<id>,limit=1]" for an id no mod registers
        from boot_test import unknown_entity
        line = "[16:30:44] [Server thread/INFO] [minecraft/MinecraftServer]: Invalid or unknown entity type 'born_in_chaos_v1:lord_pumpkin'"
        self.assertEqual(unknown_entity(line), "born_in_chaos_v1:lord_pumpkin")

    def test_unknown_item_is_not_an_unknown_entity(self):
        from boot_test import unknown_entity
        self.assertIsNone(unknown_entity("[16:30:44] [Server thread/INFO] [minecraft/MinecraftServer]: Unknown item 'm:x'"))


class ConfigLoop(unittest.TestCase):
    # 2026-12-15: Evolved Mekanism's general.toml was "corrected" 2x per second forever: two Long values
    # declared with define(), which never accepts the Integer that TOML reads back.
    LINE = ("[16:42:00] [FileWatcher-1-thread-1/WARN] [ne.ne.fm.co.ConfigTracker/CONFIG]: Configuration file "
            "/srv/config/EvolvedMekanism/general.toml is not correct. Correcting")

    def test_a_file_corrected_again_and_again_is_a_loop(self):
        from boot_test import config_loops
        other = self.LINE.replace("EvolvedMekanism/general.toml", "create-common.toml")
        self.assertEqual(config_loops([self.LINE] * 6 + [other]), {"config/EvolvedMekanism/general.toml": 6})

    def test_paths_with_spaces_and_backslashes(self):
        from boot_test import config_loops
        win = self.LINE.replace("/srv/config/EvolvedMekanism/general.toml", "C:\\My Packs\\config\\foo.toml")
        self.assertEqual(config_loops([win] * 5), {"config/foo.toml": 5})

    def test_one_correction_on_first_boot_is_normal(self):
        from boot_test import config_loops
        self.assertEqual(config_loops([self.LINE, "unrelated", self.LINE]), {})


class LocateOneAtATime(unittest.TestCase):
    # 2026-12-18: all 64 locates were written to the console at once. The server runs every queued console
    # command in one tick, the locates added up to 300 s, and the watchdog (max-tick-time 300000) killed the
    # server before the last four answered. The queue keeps one locate in flight, so each gets its own tick.
    LOC = [("minecraft:overworld", "a:one"), ("minecraft:the_nether", "b:two"), ("minecraft:the_end", "c:three")]

    def test_one_command_in_flight(self):
        q = LocateQueue(self.LOC)
        self.assertEqual(q.next_command(), "execute in minecraft:overworld run locate structure a:one\ntick sprint 1\n")
        self.assertFalse(q.feed("[Server thread/INFO]: The nearest b:two is at [1, ~, 2] (30 blocks away)"))
        self.assertFalse(q.feed("[Server thread/INFO]: Locating element a:one took 91158 ms"))
        self.assertFalse(q.feed("[Server thread/INFO]: The nearest a:one is at [1, ~, 2] (120 blocks away)"))
        self.assertTrue(q.feed(SPRINT))
        self.assertEqual(q.next_command(), "execute in minecraft:the_nether run locate structure b:two\ntick sprint 1\n")
        self.assertFalse(q.feed(SPRINT))  # a late sprint of an earlier locate is not an answer
        self.assertFalse(q.feed('Could not find a structure of type "b:two" nearby'))
        self.assertTrue(q.feed(SPRINT))
        self.assertFalse(q.done)
        q.next_command()
        self.assertTrue(q.feed('There is no structure with type "c:three"'))
        self.assertIsNone(q.next_command())
        self.assertTrue(q.done)
        self.assertEqual(q.found, {"a:one": "120 blocks", "b:two": "NOT FOUND", "c:three": "UNKNOWN ID"})

    def test_biome_entries_use_locate_biome(self):
        # 2026-12-25: Terralith ships a fixed biome list, and no check would have seen a quest biome missing from it
        q = LocateQueue([("minecraft:overworld", "biome:a:cave"), ("minecraft:overworld", "biome:a:gone"),
                         ("minecraft:overworld", "biome:a:typo")])
        self.assertEqual(q.next_command(), "execute in minecraft:overworld run locate biome a:cave\ntick sprint 1\n")
        q.feed("The nearest a:cave is at [1, 2, 3] (42 blocks away)")
        self.assertTrue(q.feed(SPRINT))
        q.next_command()
        q.feed('Could not find a biome of type "a:gone" within reasonable distance')
        self.assertTrue(q.feed(SPRINT))
        q.next_command()
        # a biome id is checked by the command parser, so the line differs from a structure's
        q.feed("Can't find element 'a:typo' of type 'minecraft:worldgen/biome'")
        self.assertEqual(q.found, {"biome:a:cave": "42 blocks", "biome:a:gone": "NOT FOUND",
                                   "biome:a:typo": "UNKNOWN ID"})
        self.assertTrue(q.done)

    def test_command_error_answers_the_locate_in_flight(self):
        # code review 2026-12-18: an unknown dimension prints no LOCATE_RE line, which stalled every later locate
        q = LocateQueue(self.LOC)
        q.next_command()
        self.assertFalse(q.feed("[Server thread/INFO]: Unknown dimension 'minecraft:overworld'"))
        self.assertTrue(q.feed(SPRINT))
        self.assertEqual(q.found, {"a:one": "COMMAND ERROR"})
        self.assertFalse(q.feed("[Server thread/INFO]: An unexpected error occurred trying to execute that command"))

    def test_slow_locate_times_out_alone(self):
        q = LocateQueue(self.LOC, per_locate=5, now=lambda: 0)
        q.next_command()
        q.now = lambda: 6
        self.assertTrue(q.overdue())
        q.skip()
        self.assertEqual(q.found, {"a:one": "TIMEOUT"})
        self.assertEqual(q.next_command(), "execute in minecraft:the_nether run locate structure b:two\ntick sprint 1\n")
        self.assertFalse(q.overdue())

    def test_expire_marks_the_rest(self):
        q = LocateQueue(self.LOC)
        q.next_command()
        q.expire()
        self.assertTrue(q.done)
        self.assertEqual(q.found, {"a:one": "TIMEOUT", "b:two": "TIMEOUT", "c:three": "TIMEOUT"})


class LocatesHaveTheirOwnClock(unittest.TestCase):
    """2026-12-30: 108 locates on a slow day ran into the 900 s meant for booting, and a healthy server was killed."""

    def test_a_new_phase_replaces_the_old_limit(self):
        hit = []
        d = Deadline(lambda what, secs: hit.append(what))
        d.start("boot", 0.2)
        d.start("locates", 0.6)
        time.sleep(0.4)
        self.assertEqual(hit, [])
        time.sleep(0.5)
        self.assertEqual(hit, ["locates"])

    def test_cancel(self):
        hit = []
        d = Deadline(lambda what, secs: hit.append(what))
        d.start("boot", 0.1)
        d.cancel()
        time.sleep(0.3)
        self.assertEqual(hit, [])


class LocateTag(unittest.TestCase):
    def test_a_structure_tag_answers_with_the_structure_it_found(self):
        q = LocateQueue([("minecraft:overworld", "#ctov:village_christmas")])
        q.next_command()
        self.assertTrue(q.feed("[x]: The nearest #ctov:village_christmas (ctov:small/village_christmas) is at [-1296, ~, 3040] (3376 blocks away)"))
        self.assertEqual(q.found, {"#ctov:village_christmas": "3376 blocks"})


class KubeJSCheck(unittest.TestCase):
    """2026-12-28: reservoirs.js calls a mod's method on every new chunk; if a mod update breaks that call, the script
    still loads "with 0 errors" and only the event logs one."""

    def check(self, *lines):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            log = pathlib.Path(d) / "logs" / "kubejs" / "server.log"
            log.parent.mkdir(parents=True)
            log.write_text("\n".join(("[16:35:13] [INFO] Loaded 5/5 KubeJS server scripts in 0.2 s with 0 errors and 0 warnings",)
                                     + lines) + "\n")
            return kubejs_check(pathlib.Path(d))

    def test_clean_log_passes(self):
        self.assertEqual(self.check("[16:35:38] [INFO] KubeJS modifications to recipe manager finished in 86.22 ms"), 0)

    def test_error_in_an_event_fails(self):
        self.assertEqual(self.check("[16:36:00] [ERROR] server_scripts:reservoirs.js#32: Error in 'ServerEvents.tick': x"), 1)


if __name__ == "__main__":
    unittest.main()

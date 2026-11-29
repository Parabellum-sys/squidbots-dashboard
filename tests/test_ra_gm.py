"""The console client and the GM command lines, against a fake world console (no server needed).

    python -B tests/test_ra_gm.py
"""
import json
import os
import socket
import sys
import tempfile
import threading
import time
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from webapp import gm, monitor, ra, realms  # noqa: E402


def fake_console(answer, received):
    """A world console on a free port: asks for the account, then answers one command with `answer`."""
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(1)

    def serve():
        conn, _ = server.accept()
        conn.sendall(b"Authentication Required\r\nUsername: ")
        received.append(conn.recv(100).decode().strip())
        conn.sendall(b"Password: ")
        received.append(conn.recv(100).decode().strip())
        conn.sendall(b"+Logged in.\r\nAC>")
        received.append(conn.recv(200).decode().strip())
        conn.sendall(answer.encode() + b"\r\nAC>")
        conn.recv(10)
        conn.close()
        server.close()
    threading.Thread(target=serve, daemon=True).start()
    return server.getsockname()[1]


class ConsoleTest(unittest.TestCase):
    def test_server_info(self):
        received = []
        port = fake_console("AzerothCore rev. x\r\nConnected players: 3. Characters in world: 412.\r\n"
                            "Server uptime: 2 hour(s) 5 minute(s).\r\nUpdate time diff: 61ms. Last 500 diffs summary:\r\n"
                            "|- Mean: 58ms", received)
        root = tempfile.mkdtemp()
        info = ra.parse_info(ra.command(root, port, "server info", timeout=5))
        self.assertEqual(received, ["local", "local", "server info"])
        self.assertEqual((info["players"], info["characters"], info["tick"], info["tickMean"]), (3, 412, 61, 58))

    def test_no_line_break_reaches_the_console(self):
        self.assertEqual(ra.clean("hello\r\n.server shutdown 1"), "hello .server shutdown 1")

    def test_unreachable(self):
        with self.assertRaises(ra.RaError):
            ra.command(tempfile.mkdtemp(), 1, "server info", timeout=2)


class GmTest(unittest.TestCase):
    def test_lines(self):
        self.assertEqual(gm._command("kick", {"guid": "42"}), ".kick 42")
        self.assertEqual(gm._command("unstuck", {"guid": 42, "where": "graveyard"}), ".unstuck 42 graveyard")
        self.assertEqual(gm._command("mute", {"guid": 42, "minutes": "15", "reason": "spam"}), ".mute 42 15 spam")
        self.assertEqual(gm._command("money", {"guid": 42, "gold": 5, "subject": 'Say "hi"', "text": "x"}),
                         '.send money 42 "Say \'hi\'" "x" 50000')
        self.assertEqual(gm._command("ban", {"account": "bob", "duration": "7d", "reason": "cheat"}),
                         ".ban account BOB 7d cheat")
        self.assertEqual(gm._command("gmlevel", {"account": "bob", "level": 2}), ".account set gmlevel BOB 2 -1")
        self.assertEqual(gm._command("announce", {"text": "Restart in 5 min\r\n.server shutdown 1"}),
                         ".announce Restart in 5 min .server shutdown 1")

    def test_refused(self):
        for action, body in (("kick", {"guid": "Roah Test"}), ("kick", {}), ("mute", {"guid": 4, "minutes": "x"}),
                             ("ban", {"account": "BOB", "duration": "forever", "reason": "x"}), ("level", {"guid": 4, "level": 99}),
                             ("unban", {"account": "a;b"}), ("ahbot", {"what": "shutdown"}), ("announce", {"text": ""}), ("nope", {})):
            with self.assertRaises(gm.GmError, msg=action):
                gm._command(action, body)


class RealmsTest(unittest.TestCase):
    def test_discover(self):
        root, here = tempfile.mkdtemp(), tempfile.mkdtemp()
        place = os.path.join(root, "Royaumes", "wildcard")
        os.makedirs(os.path.join(place, "configs", "modules"))
        open(os.path.join(place, "configs", "worldserver.conf"), "w").close()
        with open(os.path.join(place, "configs", "modules", "playerbots.conf"), "w") as handle:
            handle.write('AiPlayerbot.RandomBotAccountPrefix = "rndwc"\n')
        with open(os.path.join(place, "realm.json"), "w") as handle:
            handle.write('{"id": 2, "name": "Darkmoon", "worldPort": 8185, "raPort": 3543}')
        os.makedirs(os.path.join(root, "Royaumes", "reborn"))          # never started: no configs, not listed
        coa = realms.Realm("coa", 1, "CoA", {"auth": "acore_auth", "characters": "acore_characters",
                                              "world": "acore_world"}, root, root, [], here, "rndbot", here=here)
        found = realms.discover(root, {}, here, coa)
        self.assertEqual([r.key for r in found], ["coa", "wildcard"])
        wildcard = found[1]
        self.assertEqual((wildcard.bot_like, wildcard.db["characters"], wildcard.ra_port), ("RNDWC%", "acore_characters_wildcard", 3543))
        self.assertTrue(wildcard.file("perf.json").startswith(os.path.join(here, "data", "wildcard")))
        self.assertEqual(coa.file("history.json"), os.path.join(here, "history.json"))
        # An instance bound to its realm (a showcase): the repack's other realms are neither listed nor served.
        self.assertEqual([r.key for r in realms.discover(root, {"realmId": 6, "realmName": "Stonewake"}, here, coa)], ["coa"])
        self.assertEqual([r.key for r in realms.discover(root, {"realmName": "Stonewake"}, here, coa)], ["coa"])
        # ...and its state comes from the launcher realm it shows (Malfurion = Royaumes/living): ports and pid record.
        showcase = realms.Realm("coa", 2, "Darkmoon", dict(coa.db), root, root, [], here, "rndbot", here=here)
        self.assertEqual([r.key for r in realms.discover(root, {"realmId": 2, "realmName": "Darkmoon"}, here, showcase)], ["coa"])
        self.assertEqual((showcase.world_port, showcase.ra_port), (8185, 3543))
        self.assertEqual(showcase.pid_file, os.path.join(place, ".state.json"))

    def test_bound_to_a_folder_without_realm_json(self):
        """Stonewake on the showcase: Royaumes/stonewake added by hand (configs, Logs, no realm.json), with the same
        world port saved as Reborn's. Its key comes from its logs' folder, never from a port."""
        root, here = tempfile.mkdtemp(), tempfile.mkdtemp()
        for key, port, ra_port, saved in (("reborn", 20430, 20431, '{"id": 3, "worldPort": 20430}'), ("stonewake", 20430, 20432, None)):
            place = os.path.join(root, "Royaumes", key)
            os.makedirs(os.path.join(place, "configs", "modules"))
            with open(os.path.join(place, "configs", "worldserver.conf"), "w") as handle:
                handle.write("WorldServerPort = %d\nRa.Port = %d\n" % (port, ra_port))
            if saved:
                with open(os.path.join(place, "realm.json"), "w") as handle:
                    handle.write(saved)
        db = {"auth": "a", "characters": "c", "world": "w"}
        logs = os.path.join(root, "Royaumes", "stonewake", "Logs", "CoaBots.log")
        stonewake = realms.Realm("coa", 6, "Stonewake", dict(db), root, root, [], here, "rndbot", here=here)
        found = realms.discover(root, {"realmId": 6, "realmName": "Stonewake", "coaLog": logs}, here, stonewake)
        self.assertEqual([r.key for r in found], ["coa"])
        self.assertEqual((stonewake.world_port, stonewake.ra_port), (20430, 20432))     # its own conf, not Reborn's
        self.assertEqual(stonewake.pid_file, os.path.join(root, "Royaumes", "stonewake", ".state.json"))
        # "realmKey" names the folder too; "worldPort" and "raPort" in dashboard.json come first.
        other = realms.Realm("coa", 6, "Stonewake", dict(db), root, root, [], here, "rndbot", here=here)
        realms.discover(root, {"realmId": 6, "realmKey": "stonewake", "worldPort": 20999, "raPort": 20998}, here, other)
        self.assertEqual((other.world_port, other.ra_port), (20999, 20998))
        # Without a key nor a realm.json with its id: nothing found, nothing taken from Reborn.
        lost = realms.Realm("coa", 6, "Stonewake", dict(db), root, root, [], here, "rndbot", here=here)
        realms.discover(root, {"realmId": 6, "realmName": "Stonewake"}, here, lost)
        self.assertEqual(lost.world_port, 0)

    def test_bound_instance_keeps_its_own_record(self):
        """Malfurion on the showcase: the instance took Royaumes/living's .state.json; its pid is not "another realm's"."""
        from webapp import monitor, procinfo
        root = tempfile.mkdtemp()
        place = os.path.join(root, "Royaumes", "living")
        os.makedirs(place)
        with open(os.path.join(place, "realm.json"), "w") as handle:
            handle.write('{"id": 5, "worldPort": 20440}')
        with open(os.path.join(place, ".state.json"), "w") as handle:
            handle.write('{"pid": 38616}')
        record = os.path.join(place, ".state.json")
        realm = type("R", (), {"key": "coa", "world_port": 20440, "pid_file": record, "pid": lambda self: 38616})()
        saved = procinfo.listeners, procinfo.path_of
        procinfo.listeners = lambda: {20440: 38616}
        procinfo.path_of = lambda pid: "D:/x/Core/worldserver.exe"
        try:
            watch = monitor.Monitor.__new__(monitor.Monitor)
            watch.realms, watch.root, watch.coa_exe = [realm], root, ""
            others = watch._claimed()
            self.assertNotIn(38616, others)
            self.assertEqual(watch._pid(realm, others), 38616)
            realm.pid_file = None            # an instance of the CoA realm itself: living's world stays living's
            self.assertIn(38616, watch._claimed())
        finally:
            procinfo.listeners, procinfo.path_of = saved

    def test_world_without_record_found_by_its_port(self):
        from webapp import monitor, procinfo
        realm = type("R", (), {"key": "coa", "world_port": 8185, "pid": lambda self: 0})()
        saved = procinfo.listeners, procinfo.path_of
        procinfo.listeners = lambda: {8185: 4242, 3306: 77}
        procinfo.path_of = lambda pid: "D:/x/Core/worldserver.exe" if pid == 4242 else "D:/x/mysql/bin/mysqld.exe"
        try:
            watch = monitor.Monitor.__new__(monitor.Monitor)
            watch.coa_exe, watch.root = "", "D:/elsewhere"
            self.assertEqual(watch._pid(realm, set()), 4242)
            self.assertEqual(watch._pid(realm, {4242}), 0)    # a world another realm claims is never this one's
        finally:
            procinfo.listeners, procinfo.path_of = saved

    def test_ports_never_the_coa_realms(self):
        root, here = tempfile.mkdtemp(), tempfile.mkdtemp()
        place = os.path.join(root, "Royaumes", "reborn")
        os.makedirs(os.path.join(place, "configs", "modules"))
        with open(os.path.join(place, "configs", "worldserver.conf"), "w") as handle:
            handle.write("WorldServerPort = 8312" + chr(10) + "Ra.Port = 3660" + chr(10))
        with open(os.path.join(place, "realm.json"), "w") as handle:
            handle.write('{"id": 3}')
        coa = realms.Realm("coa", 1, "CoA", {"auth": "a", "characters": "c", "world": "w"}, root, root, [], here, "rndbot", here=here)
        reborn = realms.discover(root, {}, here, coa)[1]
        self.assertEqual((reborn.world_port, reborn.ra_port), (8312, 3660))
        os.remove(os.path.join(place, "configs", "worldserver.conf"))
        open(os.path.join(place, "configs", "worldserver.conf"), "w").close()
        reborn = realms.discover(root, {}, here, coa)[1]
        self.assertEqual((reborn.world_port, reborn.ra_port), (8285, 3643))      # the launcher's rule: CoA's + 200
        with self.assertRaises(ra.RaError):
            ra.command(root, 0, "server info")

    def test_dawnrise_realm(self):
        root, here = tempfile.mkdtemp(), tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "Royaumes", "dawnrise", "configs", "modules"))
        open(os.path.join(root, "Royaumes", "dawnrise", "configs", "worldserver.conf"), "w").close()
        with open(os.path.join(root, "Royaumes", "dawnrise", "realm.json"), "w") as handle:
            handle.write('{"id": 4}')
        coa = realms.Realm("coa", 1, "CoA", {"auth": "a", "characters": "c", "world": "w"}, root, root, [], here, "rndbot", here=here)
        dawnrise = realms.discover(root, {}, here, coa)[1]
        self.assertEqual((dawnrise.id, dawnrise.bot_like, dawnrise.db["characters"]), (4, "RNDFP%", "acore_characters_dawnrise"))
        self.assertEqual((dawnrise.world_port, dawnrise.ra_port), (8385, 3743))      # the launcher's rule: CoA's + 300

    def test_own_settings(self):
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "Royaumes", "reborn"))
        written = realms.write_own_settings(root, "reborn", {"playerbots.conf": {"AiPlayerbot.MaxRandomBots": "40",
                                                                                 "AiPlayerbot.RandomBotAccountPrefix": "x"}})
        self.assertEqual(written, ["AiPlayerbot.MaxRandomBots"])
        self.assertEqual(realms.own_settings(root, "reborn"), {"playerbots.conf": {"AiPlayerbot.MaxRandomBots": "40"}})


class MonitorTest(unittest.TestCase):
    def test_world_gone_with_its_pid_recorded_is_a_crash(self):
        here = tempfile.mkdtemp()
        realm = realms.Realm("reborn", 3, "Reborn", {"auth": "a", "characters": "c", "world": "w"}, here, here, [], here,
                             "rndwr", here=here)
        realm.pid = lambda: 42                         # the launcher still records pid 42: nobody stopped it
        watch = monitor.Monitor([realm], here, lambda key: None, every=60, use_ra=False)
        states = iter([{"running": True, "pid": 42, "at": 1}, {"running": False, "pid": None, "at": 2}])
        watch.look = lambda realm, others=(), with_ra=True: next(states)
        watch.round()
        watch.round()
        self.assertEqual([e["kind"] for e in watch.tracks["reborn"].events], ["down"])
        self.assertEqual(len(watch.crashes("reborn", 0)), 1)

    def test_crash_report_goes_to_the_realm_that_went_down(self):
        here = tempfile.mkdtemp()
        shared = os.path.join(here, "Crashes")
        os.makedirs(shared)
        make = lambda key, crashes: realms.Realm(key, 1, key, {"auth": "a", "characters": "c", "world": "w"}, here, here,  # noqa: E731
                                                 crashes, here, "rndbot", here=here)
        coa, reborn = make("coa", [shared]), make("reborn", [os.path.join(here, "none")])
        watch = monitor.Monitor([coa, reborn], here, lambda key: None, every=60, use_ra=False)
        watch.tracks["coa"].crash_seen = 0
        report = os.path.join(shared, "x_worldserver.exe_[24-10_11-38-4].txt")
        open(report, "w").close()
        watch.tracks["reborn"].event("down")
        self.assertEqual(watch._crash_reports(), {"reborn"})
        self.assertEqual([e["kind"] for e in watch.tracks["coa"].events], [])
        self.assertIn("x_worldserver", watch.tracks["reborn"].events[0]["text"])


    def test_coa_never_takes_a_realm_world_it_does_not_know(self):
        """A secondary realm's world (recorded in its .state.json) is never taken for the CoA realm's, even with
        worldserverPath set and before the dashboard knows that realm."""
        here = tempfile.mkdtemp()
        place = os.path.join(here, "Royaumes", "living")
        os.makedirs(place)
        with open(os.path.join(place, "realm.json"), "w") as out:
            json.dump({"id": 5, "worldPort": 8485}, out)
        with open(os.path.join(place, ".state.json"), "w") as out:
            json.dump({"pid": 4242}, out)
        coa = realms.Realm("coa", 1, "CoA", {"auth": "a", "characters": "c", "world": "w"}, here, here, [], here, "rndbot",
                           here=here)
        exe = os.path.join(here, "worldserver.exe")
        watch = monitor.Monitor([coa], here, lambda key: None, every=60, coa_exe=exe, use_ra=False)
        claimed = watch._claimed()
        self.assertIn(4242, claimed)
        original = monitor.procinfo.find
        monitor.procinfo.find = lambda name: {4242: exe}
        try:
            self.assertEqual(watch._pid(coa, claimed), 0)
            self.assertEqual(watch._pid(coa, set()), 4242)
        finally:
            monitor.procinfo.find = original


class EconomyFileTest(unittest.TestCase):
    """economy.json as CoA Economy 3.0 wrote it (no "features") and as 3.1 writes it (beside server_start)."""
    def read(self, envelope):
        from webapp import vivant
        here = tempfile.mkdtemp()
        realm = realms.Realm("coa", 1, "CoA", {"auth": "a", "characters": "c", "world": "w"}, here, here, [], here, "rndbot",
                             here=here)
        ctx = type("Ctx", (), {"realm": realm, "file": realm.file, "coa_log": os.path.join(here, "CoaBots.log")})()
        doc = dict({"schema": "squidbot.economy/1", "at": 1, "every": 10, "build_us": 5, "server_start": 1, "module": None,
                    "data": {"auctions": 12, "top_sales_24h": [], "crafts_24h": []}}, **envelope)
        with open(os.path.join(here, "economy.json"), "w", encoding="utf-8") as out:
            json.dump(doc, out)
        return vivant.Vivant(ctx, squidbot_dir=here)._read("economy")

    def test_published_3_0_file(self):
        answer = self.read({})
        self.assertEqual((answer["auctions"], answer["serverStart"]), (12, 1))
        self.assertNotIn("features", answer)

    def test_3_1_file(self):
        on = {"market": True, "bot_auctions": False, "artisans": True, "craft_orders": False}
        self.assertEqual(self.read({"features": on})["features"], on)


class DungeonLootTest(unittest.TestCase):
    """BotLoot.log: the last dungeon and raid finds; older lines (no " map ...") are still read, and left out of the card."""
    LINES = [
        "2026-11-24 10:00:00 Grimhold (class 8 level 60) looted Band of Accuria (17063) quality 4 ilvl 78 x1 map 409 raid boss 11502",
        "2026-11-24 10:01:00 Ilyssa (class 5 level 58) looted Runecloth (14047) quality 3 ilvl 50 x2",
        "2026-11-24 10:02:00 Torgan (class 1 level 45) looted Sul'thraze the Lasher (9372) quality 4 ilvl 48 x1 map 209 dungeon boss 8127",
        "2026-11-24 10:03:00 Mirela (class 11 level 60) looted Lockbox (16882) quality 3 ilvl 55 x1 map 229 dungeon boss 0",
        "a line that is not one",
    ]

    def journal(self, lines):
        path = os.path.join(tempfile.mkdtemp(), "BotLoot.log")
        with open(path, "w", encoding="utf-8") as out:
            out.write("\n".join(lines) + "\n")
        return path

    def test_newest_first_dungeon_lines_only(self):
        from webapp import vivant
        rows = vivant.dungeon_loot(self.journal(self.LINES))
        self.assertEqual([r["bot"] for r in rows], ["Mirela", "Torgan", "Grimhold"])
        self.assertEqual((rows[1]["map"], rows[1]["kind"], rows[1]["boss"], rows[1]["ilvl"]), (209, "dungeon", 8127, 48))
        self.assertEqual(rows[0]["boss"], 0)
        self.assertEqual(len(vivant.dungeon_loot(self.journal(self.LINES * 60))), 100)     # the 100 newest
        uncommon = "2026-11-24 10:04:00 Torgan (class 1 level 45) looted Troll Protector (9629) quality 2 ilvl 47 x1 map 209 dungeon boss 7273"
        self.assertEqual(vivant.dungeon_loot(self.journal([uncommon])), [])      # the card shows them rare or better only

    def test_one_journal_every_kind(self):
        from webapp import vivant
        rows = vivant.loot_journal(self.journal(self.LINES))
        self.assertEqual([(r["bot"], r["where"]) for r in rows],
                         [("Mirela", "dungeon"), ("Torgan", "dungeon"), ("Ilyssa", "world"), ("Grimhold", "raid")])
        many = vivant.loot_journal(self.journal(self.LINES * 50), keep=40)
        steps = {}
        for r in many:
            steps[(r["where"], vivant.loot_tier(r))] = steps.get((r["where"], vivant.loot_tier(r)), 0) + 1
        self.assertEqual(steps, {("dungeon", 3): 40, ("dungeon", 4): 40, ("raid", 4): 40, ("world", 3): 40})

    def test_an_old_epic_outlives_newer_rares(self):
        from webapp import vivant
        epic = "2026-11-20 10:00:00 Torgan (class 1 level 45) looted Sul'thraze the Lasher (9372) quality 4 ilvl 48 x1 map 209 dungeon boss 8127"
        rare = "2026-11-24 10:03:00 Mirela (class 11 level 60) looted Lockbox (16882) quality 3 ilvl 55 x1 map 229 dungeon boss 0"
        rows = vivant.loot_journal(self.journal([epic] + [rare] * 300))
        self.assertEqual(len(rows), 101)
        self.assertEqual(rows[-1]["item"], "Sul'thraze the Lasher")

    def test_journal_read_on_and_kept(self):
        from webapp import vivant
        here = tempfile.mkdtemp()
        log, store = os.path.join(here, "BotLoot.log"), os.path.join(here, "vivant-loot.json")
        with open(log, "w", encoding="utf-8") as out:
            out.write(self.LINES[0] + "\n" + self.LINES[1][:30])        # the last line is still being written
        journal = vivant.LootJournal(store)
        self.assertEqual([r["bot"] for r in journal.read(log)], ["Grimhold"])
        with open(log, "a", encoding="utf-8") as out:
            out.write(self.LINES[1][30:] + "\n")
        again = vivant.LootJournal(store)          # a restart of the dashboard: the kept finds, read on from where it stopped
        self.assertEqual([r["bot"] for r in again.read(log)], ["Ilyssa", "Grimhold"])
        self.assertEqual([r["bot"] for r in again.read(log)], ["Ilyssa", "Grimhold"])     # nothing new: nothing twice
        with open(log, "w", encoding="utf-8") as out:
            out.write(self.LINES[2] + "\n")         # a new, shorter file: read from its start
        self.assertEqual([r["bot"] for r in again.read(log)], ["Torgan", "Ilyssa", "Grimhold"])

    def test_old_format_and_no_journal(self):
        from webapp import vivant
        self.assertEqual(vivant.dungeon_loot(self.journal([self.LINES[1]])), [])
        self.assertNotIn("map", vivant.loot_line(self.LINES[1]))
        self.assertIsNone(vivant.dungeon_loot(os.path.join(tempfile.mkdtemp(), "none.log")))

    def test_card_payload(self):
        from webapp import vivant
        here = tempfile.mkdtemp()
        realm = realms.Realm("coa", 1, "CoA", {"auth": "a", "characters": "c", "world": "w"}, here, here, [], here, "rndbot",
                             here=here)
        ctx = type("Ctx", (), {"realm": realm, "file": realm.file, "coa_log": os.path.join(here, "CoaBots.log"),
                               "loot_log": os.path.join(here, "BotLoot.log"), "db": realm.db})()
        names = lambda sql: [(8127, "Antu'sul")] if "creature_template" in sql else []  # noqa: E731
        watch = vivant.Vivant(ctx, query=names, squidbot_dir=here)
        self.assertEqual(watch._dungeon_loot(0), {"log": False})
        with open(ctx.loot_log, "w", encoding="utf-8") as out:
            out.write("\n".join(self.LINES) + "\n")
        rows = watch._dungeon_loot(0)["rows"]
        self.assertEqual((rows[1]["bossName"], rows[0]["bossName"], rows[1]["mapName"]), ("Antu'sul", None, None))


class EnchantersTest(unittest.TestCase):
    """CoA Economy's enchanters (3.3.1): rare formulas, the ranking by faction, the feed, the armory's parts."""
    DB = {"characters": "c", "world": "w", "auth": "a"}

    def test_taught_spell(self):
        from webapp import enchanters
        spells = type("Dbc", (), {"get": lambda self, t, k, f, d=0: {(113193, 71): 36, (113193, 116): 64441}.get((k, f), d)})()
        self.assertEqual(enchanters.taught_spell(483, 20034, spells), 20034)          # "Learning", then the recipe's spell
        self.assertEqual(enchanters.taught_spell(113193, 0, spells), 64441)           # a spell that teaches one
        self.assertEqual(enchanters.taught_spell(7418, 0, spells), 7418)

    def test_formulas_beyond_the_trainers(self):
        from webapp import enchanters

        def query(sql):
            if "trainer_spell" in sql:
                return [("7418",)]
            if "npc_trainer" in sql:
                raise RuntimeError("no such table")
            return [("6342", "Formula: Minor Mana", "2", "483", "7418"), ("16252", "Formula: Crusader", "3", "483", "20034")]
        self.assertEqual(enchanters.Formulas(query, "w").get(), {20034: {"item": 16252, "name": "Formula: Crusader", "quality": 3}})

    def ranking(self, tables):
        from webapp import enchanters
        asked = []

        def query(sql):
            asked.append(sql)
            if "information_schema" in sql:
                return [("1" if any(t in sql for t in tables) else "0",)]
            if "character_skills s JOIN" in sql and "username" in sql:
                return [("7", "Sethi Bot", "2", "8", "70", "400", "1"), ("8", "Elyn", "4", "11", "80", "450", "0"),
                        ("9", "Bor Bot", "3", "2", "60", "300", "1")]
            if "character_spell" in sql:
                return [("8", "3")]
            if "GROUP BY enchanter" in sql:
                return [("7", "12", "340000"), ("9", "40", "900000")]
            if "coa_formula_event" in sql:
                return [("1795600000", "Elyn", "0", "20034", "Formula: Crusader", "3", "auction", "125000", "0")]
            return []
        ctx = type("Ctx", (), {"db": self.DB, "bot_like": "RNDBOT%"})()
        formulas = type("F", (), {"get": lambda self: {20034: {"item": 16252, "name": "Formula: Crusader", "quality": 3}}})()
        return enchanters.Enchanters(ctx, query, formulas).read(1795600100), asked

    def test_ranking_and_feed(self):
        got, asked = self.ranking(["coa_enchant_order", "coa_formula_event"])
        self.assertEqual([(r["name"], r["orders"], r["fees"]) for r in got["alliance"]], [("Bor Bot", 40, 900000), ("Elyn", 0, 0)])
        self.assertEqual((got["horde"][0]["name"], got["horde"][0]["skill"], got["count"]), ("Sethi Bot", 400, {"horde": 1, "alliance": 2}))
        self.assertEqual(got["alliance"][1]["rare"], 3)
        self.assertEqual(got["feed"], [{"at": 1795600000, "name": "Elyn", "faction": "alliance", "formula": "Formula: Crusader",
                                        "quality": 3, "how": "auction", "price": 125000, "bot": False}])
        self.assertIn("LEFT JOIN w.item_template it ON it.entry = f.recipe", [q for q in asked if "coa_formula_event f" in q][0])
        self.assertEqual(["f.quality >= 0" in q or "f.quality >= 3" in q for q in asked if "coa_formula_event f" in q], [True, True])
        self.assertIn("f.quality >= 3", [q for q in asked if "coa_formula_event f" in q][1])

    def test_ranking_from_the_stats_table(self):
        from webapp import enchanters
        asked = []

        def query(sql):
            asked.append(sql)
            if "information_schema" in sql:
                return [("1",)]
            if "username" in sql and "character_skills" in sql:
                return [("7", "Sethi Bot", "2", "8", "70", "400", "1")]
            if "coa_enchanter_stats" in sql:
                return [("7", "512", "12345678")]
            return []
        ctx = type("Ctx", (), {"db": self.DB, "bot_like": "RNDBOT%"})()
        got = enchanters.Enchanters(ctx, query, type("F", (), {"get": lambda self: {}})()).read(0)
        self.assertEqual((got["horde"][0]["orders"], got["horde"][0]["fees"]), (512, 12345678))
        self.assertFalse(any("GROUP BY enchanter" in q for q in asked))

    def test_loot_leaves_out_item_level_0(self):
        import json, os, tempfile
        from webapp import vivant
        egg = '2026-11-26 18:00:00 Brancas (class 26 level 8) looted The "Kodo Egg" (450886) quality 6 ilvl 0 x1'
        mask = '2026-11-26 18:01:00 Brancas (class 26 level 8) looted Red Defias Mask (7997) quality 3 ilvl 15 x1'
        pet = '2026-11-29 13:20:00 Brancas (class 26 level 8) looted Docile Night Web Hatchling (515044) quality 6 ilvl 2 x1'
        heirloom = '2026-11-29 13:21:00 Brancas (class 26 level 8) looted Some Heirloom (42943) quality 7 ilvl 1 x1'
        epic = '2026-11-29 13:22:00 Brancas (class 26 level 60) looted Some Epic (19019) quality 4 ilvl 80 x1'
        rows = vivant.loot_lines("\n".join((egg, pet, heirloom, mask, epic, "")).encode("utf-8"))
        self.assertEqual([r["itemId"] for r in rows], [7997, 19019])
        rows = rows[:1]
        with tempfile.TemporaryDirectory() as folder:
            store = os.path.join(folder, "vivant-loot.json")
            json.dump({"at": 0, "rows": [dict(vivant.loot_line(egg), where="world"), dict(vivant.loot_line(pet), where="world"),
                                         dict(rows[0])]}, open(store, "w"))
            self.assertEqual([r["itemId"] for r in vivant.LootJournal(store).rows], [7997])

    def test_page_versions_its_static_files(self):
        import hashlib, os, squidbots
        page = squidbots.versioned_page().decode("utf-8")
        body = open(os.path.join(squidbots.HERE, "static", "dashboard.js"), "rb").read()
        self.assertIn('src="static/dashboard.js?v=%s"' % hashlib.sha1(body).hexdigest()[:10], page)
        self.assertIn('href="static/dashboard.css?v=', page)
        self.assertNotIn('src="static/vivant.js"', page)

    def test_realm_name_from_realmlist(self):
        import squidbots
        realm = type("R", (), {"key": "coa", "id": 5, "name": "Conquest of Azeroth"})()
        ctx = type("C", (), {"realm": realm, "db": {"auth": "acore_auth"}})()
        asked = []
        old_mysql, old_name = squidbots.mysql, squidbots.SETTINGS.pop("realmName", None)
        squidbots.mysql = lambda sql: asked.append(sql) or [["Malfurion"]]
        squidbots._REALMLIST_READ.discard("coa")
        try:
            squidbots.realmlist_name(ctx)
            squidbots.realmlist_name(ctx)
        finally:
            squidbots.mysql = old_mysql
            if old_name:
                squidbots.SETTINGS["realmName"] = old_name
            squidbots._REALMLIST_READ.discard("coa")
        self.assertEqual(realm.name, "Malfurion")
        self.assertEqual(asked, ["SELECT name FROM acore_auth.realmlist WHERE id = 5"])

    def test_older_server_waits(self):
        got, _ = self.ranking([])
        self.assertEqual((got["orders"], got["journal"], got["feed"]), (False, False, []))
        self.assertEqual(got["horde"][0]["orders"], None)          # the page says it waits, not 0

    def test_public_page_keeps_the_bots_only(self):
        import squidbots
        got, _ = self.ranking(["coa_enchant_order", "coa_formula_event"])
        public = squidbots.public_vivant({"enchanters": got, "demo": []})["enchanters"]
        self.assertEqual([r["name"] for r in public["alliance"]], ["Bor Bot"])
        self.assertEqual(public["feed"], [])
        self.assertNotIn("bot", public["horde"][0])

    def test_enchanted_by(self):
        from webapp import armory
        sheet = armory.Armory.__new__(armory.Armory)
        sheet.chars = "c"
        sheet.query = lambda sql: [("12345", "1900", "1795600000", "Sethi Bot")]
        gear = [{"entry": 12345, "enchantId": 1900}, {"entry": 12345, "enchantId": 0}, {"entry": 777, "enchantId": 1900}]
        events = [{"at": 1795600030, "kind": "enchant", "entry": 12345, "source": "artisan", "enchantId": 1900},
                  {"at": 1795500000, "kind": "enchant", "entry": 12345, "source": "artisan", "enchantId": 1900}]
        sheet._enchanted_by(7, gear, events, True)
        self.assertEqual([g.get("enchantedBy") for g in gear], ["Sethi Bot", None, None])
        self.assertEqual([e.get("enchantedBy") for e in events], ["Sethi Bot", None])
        self.assertFalse(any("enchantId" in x for x in gear + events))


class GearTest(unittest.TestCase):
    def test_summary_by_band(self):
        from webapp import gear
        people = [("0", "10", "60"), ("5", "4", "220")]
        items = [("0", "1", "100", "800", "95", "5", "2"), ("0", "2", "20", "300", "20", "10", "0"),
                 ("5", "3", "60", "3600", "60", "0", "6")]
        bands = gear.summarize(people, items)["bands"]
        low, high = bands
        self.assertEqual((low["from"], low["to"], low["bots"], low["level"], low["items"]), (1, 10, 10, 6.0, 120))
        self.assertEqual((low["ilvl"], low["self"], low["other"], low["quality"]), (9.2, 12.5, 1.7, {"1": 100, "2": 20}))
        self.assertEqual(low["empty"], round(100 * (1 - 115 / 160), 1))
        self.assertEqual((high["from"], high["ilvl"], high["empty"]), (51, 60.0, round(100 * (1 - 60 / 64), 1)))

    def test_daily_point_keeps_gold_levels_and_battlegrounds(self):
        from webapp import gear, vivant
        self.assertEqual(vivant.percentile_levels([5, 0, 3, 2]), {"p10": 1, "p50": 1, "p90": 4})
        self.assertEqual(vivant.percentile_levels([]), {})
        out = {"demo": [], "economy": {"gold_bots": 123456}, "world": {"leveling": {"bots": [0, 10]}}}
        self.assertEqual(vivant.day_extra(out), {"gold": 123456, "p10": 2, "p50": 2, "p90": 2})
        self.assertEqual(vivant.day_extra(dict(out, demo=["economy", "world"])), {})
        g = gear.Gear.__new__(gear.Gear)
        g.last, g.extra = {}, lambda: {"gold": 5, "p50": None}
        kept = g._keep({"at": 1000, "bands": [], "bgToday": 7, "maxLevel": 40})
        self.assertEqual({k: kept["days"][0].get(k) for k in ("bg", "maxLevel", "gold", "p50")}, {"bg": 7, "maxLevel": 40, "gold": 5, "p50": None})

    def test_gold_one_value_a_day_for_90_days(self):
        from webapp import gear
        gold = {"days": [], "money": {}}
        gold = gear.keep_gold(gold, "2026-11-01", {"1": 100, "2": 50})
        gold = gear.keep_gold(gold, "2026-11-01", {"1": 120})          # same day: replaced, 2 not seen this time
        self.assertEqual(gold, {"days": ["2026-11-01"], "money": {"1": [120]}})
        gold = gear.keep_gold(gold, "2026-11-02", {"3": 7})
        self.assertEqual(gold["money"], {"1": [120, None], "3": [None, 7]})
        for day in range(3, 95):
            gold = gear.keep_gold(gold, "2026-12-%03d" % day, {"3": day})
        self.assertEqual(len(gold["days"]), gear.KEEP_DAYS)
        self.assertNotIn("1", gold["money"])                            # gone with its last kept day
        self.assertEqual(gold["money"]["3"][-1], 94)

    def test_enchanted_share_by_band(self):
        from webapp import gear
        people = [("0", "10", "60")]
        items = [("0", "2", "80", "800", "80", "0", "0", "20"), ("0", "3", "20", "300", "20", "0", "0", "10")]
        self.assertEqual(gear.summarize(people, items)["bands"][0]["ench"], 30.0)

    def test_survey_in_the_background_once_an_hour(self):
        from webapp import gear
        here = tempfile.mkdtemp()
        realm = realms.Realm("coa", 1, "CoA", {"auth": "a", "characters": "c", "world": "w"}, here, here, [], here, "rndbot",
                             here=here)
        ctx = type("Ctx", (), {"realm": realm, "file": realm.file, "db": realm.db, "bot_like": realm.bot_like})()
        asked = []
        def query(sql):
            asked.append(sql)
            if "MAX(level)" in sql:
                return [("39",)]
            if "pvpstats_battlegrounds" in sql:
                raise RuntimeError("Table 'c.pvpstats_battlegrounds' doesn't exist")
            return [("0", "2", "10")] if "COUNT(*), SUM(c.level)" in sql else [("0", "2", "30", "300", "30", "3", "0")]
        survey = gear.Gear(ctx, query, say=lambda *a, **k: None)
        self.assertIsNone(survey.get()["at"])
        for _ in range(50):
            if not survey.running:
                break
            time.sleep(0.05)
        got = survey.get()
        self.assertIsNone(got["error"])
        self.assertEqual((got["bands"][0]["ilvl"], len(got["days"]), len(asked)), (10.0, 1, 6))
        # the gold query's rows (guid, money): the fake answers ("0", "2", ...), so character 0 has 2 copper today
        self.assertEqual([v for _, v in survey.gold_of(0)], [2])
        self.assertTrue(os.path.exists(realm.file("vivant-gold.json")))
        self.assertNotIn("money", survey.last)
        self.assertEqual((got["maxLevel"], got["bgToday"]), (39, None))
        self.assertTrue(got["maxSince"])
        self.assertTrue(os.path.exists(realm.file("vivant-gear.json")))


class StoreStatisticsTest(unittest.TestCase):
    def test_read_in_the_realms_worldserver_conf(self):
        from webapp import vivant
        here = tempfile.mkdtemp()
        modules = os.path.join(here, "Royaumes", "living", "configs", "modules")
        os.makedirs(modules)
        with open(os.path.join(here, "Royaumes", "living", "configs", "worldserver.conf"), "w") as out:
            out.write("Battleground.StoreStatistics.Enable = 0\nBattleground.StoreStatistics.Enable = 1\n")
        realm = realms.Realm("coa", 1, "CoA", {"auth": "a", "characters": "c", "world": "w"}, here, here, [], here, "rndbot",
                             here=here)
        ctx = type("Ctx", (), {"realm": realm, "file": realm.file, "config_dir": modules,
                               "coa_log": os.path.join(here, "CoaBots.log")})()
        self.assertEqual(vivant.Vivant(ctx)._store_statistics(), "1")


class HourlyLinesTest(unittest.TestCase):
    def test_enchanters_and_capitals(self):
        from webapp import vivant
        path = os.path.join(tempfile.mkdtemp(), "CoaBots.log")
        with open(path, "w", encoding="utf-8") as out:
            out.write("2026-11-24 09:00:00 CoaEconomy: enchanters (last hour): 3 online, 9 tries, 4 enchantments put on, 1 items "
                      "disenchanted; nothing put on: 1 no recipe, 0 no rod, 2 no reagent, 0 no gold, 2 no gain\n"
                      "2026-11-24 09:00:01 city squares (last hour): city unstick: 5 in the floor, 2 still, 0 over the hour's cap, "
                      "1 with no checked arrival; found in capitals: Stormwind City 12, Orgrimmar 7 | Bob 1 2 3\n"
                      "2026-11-24 10:00:00 CoaEconomy: enchanters (last hour): 4 online, 12 tries, 6 enchantments put on, 2 items "
                      "disenchanted; nothing put on: 0 no recipe, 1 no rod, 3 no reagent, 0 no gold, 2 no gain\n"
                      "2026-11-24 10:00:05 something else\n")
        found = vivant.hourly_lines(path)
        self.assertEqual((found["enchanters"]["enchanted"], found["enchanters"]["noReagent"]), (6, 3))
        self.assertEqual((found["capitals"]["floor"], found["capitals"]["still"], found["capitals"]["off"]), (5, 2, False))
        self.assertEqual(found["capitals"]["zones"], [["Stormwind City", 12], ["Orgrimmar", 7]])
        self.assertIsNone(vivant.hourly_lines(path + ".none"))


class PublicCopyTest(unittest.TestCase):
    def test_public_script_names_no_private_url(self):
        """The public copy is refused when a private URL is left outside the private markers (comments included)."""
        import re
        script = open(os.path.join(HERE, "static", "dashboard.js"), encoding="utf-8").read()
        public = re.sub(r"/\* private:start \*/.*?/\* private:end \*/", "", script, flags=re.S)
        left = [line.strip() for line in public.splitlines() if "/api/" in line
                and not line.strip().startswith(("const API = ", "const PVP_API = ", "const REALMS_API = "))]
        self.assertEqual(left, [])



class PublicLivingWorldTest(unittest.TestCase):
    def test_public_copy_drops_logs_errors_demo_and_possible_player_names(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("squidbots_public", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "squidbots.py"))
        sb = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sb)
        payload = {"demo": ["monde"], "missing": [], "log": ["C:/x error"], "events": [{"text": "x"}], "monde": {"server_firsts": [{"by": "Real"}]},
                   "economy": {"error": "mysql at C:/db", "orders": [{"buyer": "Real", "bot": "Thorgal"}]},
                   "world": {"groups": {"running": [{"leader": "Real", "players": 1}]}}, "groups": {"dc": [{"players": ["Real"], "comp": [{"name": "Bot"}]}]},
                   "gear": {"error": "x", "bands": []}}
        out = sb.public_vivant(payload)
        text = json.dumps(out)
        self.assertNotIn("Real", text)
        self.assertNotIn("error", text)
        self.assertNotIn("log", out)
        self.assertIsNone(out["monde"])
        self.assertEqual(out["missing"], ["monde"])
        self.assertEqual(out["world"]["groups"]["running"][0]["players"], 1)
        self.assertIn("Thorgal", text)
        self.assertIn("Bot", text)
        self.assertIn("static/vivant.js", sb.public_files())


class AuctionBuysTest(unittest.TestCase):
    def test_hourly_counts_and_last_buys(self):
        from webapp import vivant
        path = os.path.join(tempfile.mkdtemp(), "BotLoot.log")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("2026-11-24 10:00:00 auction buys (last hour, classic bots): 12 visits, 3 without budget, 5 with nothing worth it, "
                         "3 upgrades and 1 bags bought for 4500c\n"
                         "2026-11-24 10:00:00 auction buys (last hour, self-found bots): 2 visits, 0 without budget, 2 with nothing worth it, "
                         "0 upgrades and 0 bags bought for 0c\n"
                         "2026-11-24 10:05:00 Lyria (class 8 level 20) looted Silk Cloth (4306) quality 1 ilvl 25 x2\n"
                         "2026-11-24 10:10:00 auction buy: Thorgal (level 24, classic, 15000c, budget 3000c) bought 2041 for 2500c (an upgrade, gain 6.5)\n")
        got = vivant.auction_buys(path)
        self.assertEqual((got["hourly"]["classic"]["upgrades"], got["hourly"]["classic"]["spent"], got["hourly"]["selfFound"]["visits"]), (3, 4500, 2))
        self.assertEqual(len(got["rows"]), 1)
        row = got["rows"][0]
        self.assertEqual((row["bot"], row["level"], row["item"], row["price"], row["upgrade"], row["gain"], row["selfFound"]),
                         ("Thorgal", 24, 2041, 2500, True, 6.5, False))
        self.assertIsNone(vivant.auction_buys(path + ".none"))


class ItemOriginTest(unittest.TestCase):
    def test_read_only_when_the_table_exists(self):
        from webapp import armory
        asked = []
        exists = {"v": "0"}

        def query(sql):
            asked.append(sql)
            if "information_schema" in sql:
                return [(exists["v"],)]
            return [("4", "loot", "1234"), ("15", "quest", "0")]
        sheet = armory.Armory.__new__(armory.Armory)
        sheet.query, sheet.chars, sheet.tables = query, "c", {}
        self.assertEqual(sheet._origins(7), {})
        self.assertEqual(len(asked), 1)
        exists["v"], sheet.tables = "1", {}
        self.assertEqual(sheet._origins(7), {4: ("loot", 1234), 15: ("quest", 0)})


class ItemEventTest(unittest.TestCase):
    """The sheet's latest changes: coa_item_event (3.3.1), else coa_item_origin (3.3), else no block."""
    def sheet(self, tables, rows):
        from webapp import armory
        asked = []

        def query(sql):
            asked.append(sql)
            if "information_schema" in sql:
                return [("1" if any(t.encode().hex() in sql for t in tables) else "0",)]
            return rows
        sheet = armory.Armory.__new__(armory.Armory)
        sheet.query, sheet.chars, sheet.world, sheet.tables = query, "c", "w", {}
        sheet.dbc = type("Dbc", (), {"text": lambda self, table, row, col: "Crusader" if row == 1900 else ""})()
        return sheet, asked

    def test_event_table_first(self):
        sheet, asked = self.sheet(["coa_item_event", "coa_item_origin"],
                                  [("1795600000", "enchant", "12345", "", "1900", "Sword", "3"),
                                   ("1795590000", "equip", "12345", "craft", "0", "Sword", "3")])
        got = sheet._events(7)
        self.assertEqual(got["from"], "event")
        self.assertEqual(got["rows"][0], {"at": 1795600000, "kind": "enchant", "entry": 12345, "name": "Sword", "quality": 3,
                                          "source": "", "enchant": "Crusader", "enchantId": 1900})
        self.assertEqual(got["rows"][1]["source"], "craft")
        self.assertIn("coa_item_event", asked[-1])
        self.assertIn("ORDER BY e.id DESC LIMIT 10", asked[-1])
        self.assertIn("LEFT JOIN c.coa_item_origin o ON o.item = e.item", asked[-1])

    def test_regear_line(self):
        sheet, _ = self.sheet(["coa_item_event"], [("1795590000", "regear", "0", "autogear", "14", "", "0")])
        row = sheet._events(7)["rows"][0]
        self.assertEqual((row["kind"], row["count"], row["name"], row["source"]), ("regear", 14, "", "autogear"))

    def test_gift_names_its_giver(self):
        sheet, asked = self.sheet(["coa_item_event"], [("1795590000", "equip", "4", "gift", "42", "Ring", "2")])
        events = sheet._events(7)
        self.assertEqual(events["rows"][0]["giverGuid"], 42)
        gear = [{"origin": "gift", "originDetail": 42}, {"origin": "gift", "originDetail": 99}, {"origin": "loot", "originDetail": 42}]
        sheet.query = lambda sql: asked.append(sql) or [("42", "Sethi")]
        sheet._name_givers(gear + events["rows"])
        self.assertIn("WHERE guid IN (42,99)", asked[-1])
        self.assertEqual([g.get("giver") for g in gear], ["Sethi", None, None])
        self.assertEqual(events["rows"][0]["giver"], "Sethi")
        self.assertNotIn("giverGuid", events["rows"][0])

    def test_event_table_without_origin_table(self):
        sheet, asked = self.sheet(["coa_item_event"], [("1795590000", "equip", "4", "", "0", "Ring", "2")])
        self.assertEqual(sheet._events(7)["rows"][0]["source"], "")
        self.assertNotIn("coa_item_origin o", asked[-1])

    def test_origin_table_when_no_event_table(self):
        sheet, asked = self.sheet(["coa_item_origin"], [("1795590000", "equip", "4", "loot", "598", "", "2")])
        got = sheet._events(7)
        self.assertEqual((got["from"], got["rows"][0]["name"], got["rows"][0]["source"]), ("origin", "Item 4", "loot"))
        self.assertIn("coa_item_origin", asked[-1])

    def test_no_block_on_an_older_server(self):
        sheet, asked = self.sheet([], [])
        self.assertIsNone(sheet._events(7))
        self.assertTrue(all("information_schema" in sql for sql in asked))

    def test_no_block_when_the_table_has_another_shape(self):
        sheet, _ = self.sheet(["coa_item_event"], [])
        sheet.query = lambda sql: [("1",)] if "information_schema" in sql else (_ for _ in ()).throw(RuntimeError("Unknown column"))
        self.assertIsNone(sheet._events(7))


class UnattendedSurveyTest(unittest.TestCase):
    def test_wakes_the_modules_then_surveys_once_an_hour(self):
        from webapp import vivant
        here = tempfile.mkdtemp()
        realm = realms.Realm("coa", 1, "CoA", {"auth": "a", "characters": "c", "world": "w"}, here, here, [], here, "rndbot",
                             here=here)
        ctx = type("Ctx", (), {"realm": realm, "file": realm.file, "coa_log": os.path.join(here, "CoaBots.log"),
                               "loot_log": os.path.join(here, "BotLoot.log"), "db": realm.db})()
        watch = vivant.Vivant(ctx, query=lambda sql: [], squidbot_dir=here)
        asked = []
        watch.get = lambda: asked.append(1)
        stop, up = threading.Event(), {"v": True}
        running = lambda: up["v"]  # noqa: E731
        watch.gear.last = {"at": time.time()}                     # a visitor or the public copy surveyed this hour
        self.assertFalse(watch.unattended(running, stop, poll=0))
        watch.gear.last, up["v"] = {"at": 0}, False                 # realm stopped: nothing
        self.assertFalse(watch.unattended(running, stop, poll=0))
        self.assertEqual(asked, [])
        up["v"] = True
        stop.set()                                                  # stopping: one ask, then out
        self.assertFalse(watch.unattended(running, stop, poll=5))
        self.assertEqual(asked, [1])


class SurveyAfterWakeTest(unittest.TestCase):
    """The showcase on 24/11 19:27: the public copy asks every minute (watch.json always fresh), the hourly survey falls
    due and started in that same call, on world.json and economy.json written before: the old gold and levels."""

    def setUp(self):
        from webapp import vivant
        self.vivant = vivant
        self.here = here = tempfile.mkdtemp()
        realm = realms.Realm("coa", 1, "CoA", {"auth": "a", "characters": "c", "world": "w"}, here, here, [], here, "rndbot",
                             here=here)
        ctx = type("Ctx", (), {"realm": realm, "file": realm.file, "coa_log": os.path.join(here, "CoaBots.log"),
                               "loot_log": os.path.join(here, "BotLoot.log"), "db": realm.db})()
        self.watch = vivant.Vivant(ctx, query=lambda sql: [], squidbot_dir=here)
        self.started = []
        self.said = []
        self.watch.gear.say = lambda line, **kw: self.said.append(line)

        def run(why=None):
            self.watch.gear.why_seen = why
            self.started.append(time.time())
        self.watch.gear._run = run
        self.watch.gear.last = {"at": 0}

    def write(self, at):
        for topic in ("world", "economy"):
            with open(os.path.join(self.here, topic + ".json"), "w", encoding="utf-8") as out:
                json.dump({"schema": "squidbot.%s/%d" % (topic, self.vivant.MAJOR), "at": at, "every": 30, "data": {}}, out)
            os.utime(os.path.join(self.here, topic + ".json"), ns=(int(at * 1e9),) * 2)

    def test_due_survey_waits_for_files_written_after(self):
        self.write(time.time() - 3600)
        self.watch.get()                              # the public copy's call: the survey falls due, files old
        self.assertEqual(self.started, [])
        self.watch.get()                              # a minute later, the module has not written yet
        self.assertEqual(self.started, [])
        self.write(time.time() + 1)                   # the module wrote again
        self.watch.get()
        self.assertEqual(len(self.started), 1)
        why = self.watch.gear.why_seen
        self.assertEqual((why["reason"], why["world_at"] > why["due"]), ("fresh", True))
        self.assertTrue(any("started (fresh)" in line for line in self.said))
        g = self.watch.gear
        g.last = {}
        point = g._keep({"at": time.time(), "bands": []}, why)["days"][0]
        self.assertEqual((point["reason"], point["waited"], point["world_at"]), ("fresh", why["waited"], why["world_at"]))

    def test_gives_up_waiting_after_the_limit(self):
        self.write(time.time() - 3600)
        self.watch.get()
        self.watch.due_since -= self.vivant.FRESH_MAX
        self.watch.get()
        self.assertEqual(len(self.started), 1)
        self.assertEqual(self.watch.gear.why_seen["reason"], "timeout")

    def test_unattended_wake_then_survey(self):
        self.write(time.time() - 3600)
        stop = threading.Event()
        threading.Timer(0.3, lambda: self.write(time.time() + 1)).start()
        self.assertTrue(self.watch.unattended(lambda: True, stop, poll=0.1))
        self.assertEqual(len(self.started), 1)
        self.assertTrue(os.path.exists(os.path.join(self.here, "watch.json")))

if __name__ == "__main__":
    unittest.main()

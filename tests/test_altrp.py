"""Alts' personality on the module's table (made-up characters): the fake mysql of test_legends, the same queries."""
import unittest

from test_legends import FakeMysql
from webapp import altrp, legends


def realm(table=True):
    db = FakeMysql(table=False)
    sql = db.db
    sql.execute("ATTACH ':memory:' AS chars")
    sql.execute("ATTACH ':memory:' AS auth")
    sql.execute("CREATE TABLE chars.characters (guid INT, account INT, name TEXT, level INT, class INT, race INT)")
    sql.execute("CREATE TABLE auth.account (id INT, username TEXT)")
    sql.executemany("INSERT INTO auth.account VALUES (?,?)", [(1, "PLAYER"), (2, "RNDBOT7"), (3, "AHBOT")])
    sql.executemany("INSERT INTO chars.characters VALUES (?,?,?,?,?,?)",
                    [(11, 1, "Brumgar", 80, 1, 3), (12, 1, "Elia", 80, 5, 4), (21, 2, "Randbot", 40, 1, 1), (31, 3, "Seller", 1, 1, 1)])
    if table:
        sql.execute("CREATE TABLE playerbots_coa_mind_alt_rp (guid INT PRIMARY KEY, account INT, mood TEXT DEFAULT '',"
                    " text TEXT DEFAULT '', state TEXT DEFAULT 'auto', updated_at INT DEFAULT 0)")
    store = altrp.AltRp(lambda q: db(q.replace("ON DUPLICATE KEY UPDATE", "ON CONFLICT(guid) DO UPDATE SET")),
                        {"characters": "chars", "auth": "auth", "playerbots": "acore_playerbots"}, "RNDBOT%")
    return db, store


class AltRpTest(unittest.TestCase):
    def test_list_edit_auto_off(self):
        db, store = realm()
        self.assertEqual(store.payload()["rows"], [])            # no profile until the server makes one
        db("INSERT INTO playerbots_coa_mind_alt_rp VALUES (11, 1, 'joker', '', 'auto', 5), (12, 1, 'shy', '', 'auto', 5)")
        got = store.payload()
        self.assertEqual([(r["name"], r["state"], r["mood"]) for r in got["rows"]], [("Brumgar", "auto", "joker"), ("Elia", "auto", "shy")])
        got, errors = store.change("edit", {"guid": 11, "mood": "grumpy", "text": "Never pleased,\nteasing."})
        self.assertIsNone(errors)
        brum = got["rows"][0]
        self.assertEqual((brum["mood"], brum["text"], brum["state"]), ("grumpy", "Never pleased, teasing.", "edited"))
        self.assertEqual(db("SELECT account FROM playerbots_coa_mind_alt_rp WHERE guid = 11")[0][0], "1")
        self.assertGreater(int(db("SELECT updated_at FROM playerbots_coa_mind_alt_rp")[0][0]), 1700000000)
        got, _ = store.change("auto", {"guid": 11})
        self.assertEqual((got["rows"][0]["state"], got["rows"][0]["text"]), ("auto", ""))
        got, _ = store.change("off", {"guid": 12})
        self.assertEqual(got["rows"][1]["state"], "off")

    def test_refused(self):
        _, store = realm()
        self.assertIn("guid", store.change("edit", {"guid": 21, "mood": "kind"})[1])     # a random bot, not an alt
        self.assertIn("guid", store.change("edit", {"guid": 31, "mood": "kind"})[1])     # the auction house
        self.assertIn("guid", store.change("edit", {"guid": "11 OR 1=1", "mood": "kind"})[1])
        self.assertIn("mood", store.change("edit", {"guid": 11, "mood": "evil"})[1])
        self.assertIn("text", store.change("edit", {"guid": 11, "text": "x" * 201})[1])
        self.assertIn("text", store.change("edit", {"guid": 11})[1])
        self.assertIn("action", store.change("drop", {"guid": 11})[1])
        _, missing = realm(table=False)
        self.assertTrue(missing.payload()["missing"])

    def test_filter_warnings(self):
        self.assertEqual(legends.warnings("Hates BOTS."), ["bot"])
        self.assertEqual(legends.warnings("A robot."), ["bot"])                 # in the module's list too
        self.assertEqual(legends.warnings("A SquidBots fan, bothered, l'ébot, bot2."), [])
        self.assertEqual(legends.warnings("Short. " + "y" * 111 + "."), ["sentence"])
        self.assertEqual(legends.warnings("x" * 100 + ". " + "y" * 100 + "!"), [])


if __name__ == "__main__":
    unittest.main()

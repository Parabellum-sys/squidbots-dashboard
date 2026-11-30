"""IA Legends on the module's table (made-up legends): a fake mysql on SQLite, the same queries."""
import re
import sqlite3
import unittest

from webapp import legends


class FakeMysql:
    """squidbots.mysql over SQLite: rows of strings, NULL as "NULL", the hex literals of armory.sql_value."""

    def __init__(self, table=True):
        self.db = sqlite3.connect(":memory:")
        if table:
            self.db.execute("CREATE TABLE playerbots_coa_mind_legends (slug TEXT PRIMARY KEY, name TEXT, aliases TEXT, topo TEXT,"
                            " state TEXT, shipped_name TEXT, shipped_aliases TEXT, shipped_topo TEXT, updated_at INT)")

    def __call__(self, sql):
        sql = sql.replace("acore_playerbots.", "")
        sql = re.sub(r"_utf8mb4 X'([0-9a-f]*)'", r"CAST(X'\1' AS TEXT)", sql)
        sql = sql.replace("UNIX_TIMESTAMP()", "CAST(strftime('%s', 'now') AS INT)")
        try:
            rows = self.db.execute(sql).fetchall()
        except sqlite3.OperationalError as error:
            raise RuntimeError("ERROR 1146 (42S02): " + str(error))
        self.db.commit()
        return [["NULL" if v is None else str(v) for v in row] for row in rows]

    def ship(self, slug, name, aliases, topo):
        """What the module's update does: shipped_* always, name/aliases/topo only while the row is shipped."""
        old = self.db.execute("SELECT state FROM playerbots_coa_mind_legends WHERE slug=?", (slug,)).fetchone()
        if old is None:
            self.db.execute("INSERT INTO playerbots_coa_mind_legends VALUES (?,?,?,?,'shipped',?,?,?,1)",
                            (slug, name, aliases, topo, name, aliases, topo))
        else:
            self.db.execute("UPDATE playerbots_coa_mind_legends SET shipped_name=?, shipped_aliases=?, shipped_topo=? WHERE slug=?",
                            (name, aliases, topo, slug))
            self.db.execute("UPDATE playerbots_coa_mind_legends SET name=?, aliases=?, topo=? WHERE slug=? AND state='shipped'",
                            (name, aliases, topo, slug))


def shipped_db():
    db = FakeMysql()
    db.ship("aldo-rex", "Aldo Rex", "Aldo|Bridgekeeper", "Held the bridge alone for a whole night.")
    db.ship("mira-vale", "Mira Vale", "", "Mapped every cave of the old coast.")
    return db


def states(payload):
    return {r["key"]: r["state"] for r in payload["rows"]}


class CleanTest(unittest.TestCase):
    def test_limits_and_one_line(self):
        legend, errors = legends.clean({"name": " Aldo\nRex ", "aliases": "Al, al, Rex\t", "text": "a\r\nb\x00c"})
        self.assertEqual((legend, errors), ({"name": "Aldo Rex", "aliases": ["Al", "Rex"], "text": "a b c"}, {}))
        _, errors = legends.clean({"name": "x" * 25, "aliases": ["y" * 25] + list("abcde"), "text": "z" * 301})
        self.assertEqual(sorted(errors), ["aliases", "name", "text"])
        _, errors = legends.clean({"name": "", "text": ""})
        self.assertEqual(sorted(errors), ["name", "text"])
        # "=Name" counts only as written: two spellings stay, a bare "=" goes
        self.assertEqual(legends.clean({"name": "Jealous Sound", "aliases": "=Jealous, =JEALOUS, =Jealous, =", "text": "x"})[0]["aliases"],
                         ["=Jealous", "=JEALOUS"])
        # what the module strips is stripped here too, so the page shows what is kept; "|" joins the aliases
        self.assertEqual(legends.clean({"name": "<b>A</b>", "aliases": ["x|y"], "text": 'say {"hi"} `\\'})[0],
                         {"name": "bA/b", "aliases": ["xy"], "text": "say hi"})


class TableTest(unittest.TestCase):
    def test_edit_delete_restore(self):
        db = shipped_db()
        store = legends.Legends(db, {"playerbots": "acore_playerbots"})
        self.assertEqual(states(store.payload()), {"aldo-rex": "shipped", "mira-vale": "shipped"})
        got, errors = store.change("edit", {"key": "aldo-rex", "name": "Aldo Rex", "aliases": ["Aldo"], "text": "New text."}, now=5)
        self.assertIsNone(errors)
        row = [r for r in got["rows"] if r["key"] == "aldo-rex"][0]
        self.assertEqual((row["state"], row["text"], row["shipped"]["text"]),
                         ("edited", "New text.", "Held the bridge alone for a whole night."))
        got, _ = store.change("delete", {"key": "mira-vale"}, now=6)
        mira = [r for r in got["rows"] if r["key"] == "mira-vale"][0]
        self.assertEqual((mira["state"], mira["name"]), ("deleted", "Mira Vale"))
        self.assertEqual(db("SELECT COUNT(*) FROM playerbots_coa_mind_legends")[0][0], "2")   # a tombstone, no DELETE
        got, _ = store.change("restore", {"key": "aldo-rex"})
        self.assertEqual(states(got)["aldo-rex"], "shipped")
        self.assertEqual([r for r in got["rows"] if r["key"] == "aldo-rex"][0]["aliases"], ["Aldo", "Bridgekeeper"])
        got, _ = store.change("restore", {"key": "mira-vale"})
        self.assertEqual(states(got)["mira-vale"], "shipped")
        # edited back to the shipped text: shipped again, so the next update rewrites it
        store.change("edit", {"key": "mira-vale", "name": "Mira Vale", "aliases": [], "text": "x"})
        got, _ = store.change("edit", {"key": "mira-vale", "name": "Mira Vale", "aliases": [],
                                       "text": "Mapped every cave of the old coast."})
        self.assertEqual(states(got)["mira-vale"], "shipped")

    def test_update_never_undoes_the_player(self):
        db = shipped_db()
        store = legends.Legends(db, {})
        store.change("edit", {"key": "aldo-rex", "name": "Aldo Rex", "aliases": [], "text": "Mine."})
        store.change("delete", {"key": "mira-vale"})
        got, _ = store.change("add", {"name": "Toma Brin", "aliases": "Toma", "text": "Baked bread for the whole camp."}, now=1700)
        self.assertEqual(states(got)["player-1700"], "added")
        got, _ = store.change("add", {"name": "Sela Dorn", "text": "Tamed the storm."}, now=1700)
        self.assertIn("player-1700-2", states(got))
        db.ship("aldo-rex", "Aldo Rex", "Aldo", "Changed by the update.")
        db.ship("mira-vale", "Mira Vale", "", "Changed too.")
        db.ship("nel-ash", "Nel Ash", "", "A new one.")
        rows = {r["key"]: r for r in store.payload()["rows"]}
        self.assertEqual((rows["aldo-rex"]["state"], rows["aldo-rex"]["text"], rows["aldo-rex"]["shipped"]["text"]),
                         ("edited", "Mine.", "Changed by the update."))
        self.assertEqual((rows["mira-vale"]["state"], rows["nel-ash"]["state"], rows["player-1700"]["state"]),
                         ("deleted", "shipped", "added"))

    def test_errors_and_own_legend(self):
        self.assertEqual(legends.Legends(FakeMysql(table=False), {}).payload()["missing"], True)
        store = legends.Legends(FakeMysql(), {})
        self.assertEqual(store.payload()["rows"], [])
        self.assertIn("name", store.change("add", {"name": "", "text": "x"})[1])
        self.assertIn("key", store.change("edit", {"key": "nope", "name": "A", "text": "b"})[1])
        self.assertIn("key", store.change("edit", {"key": "x' OR 1=1 --", "name": "A", "text": "b"})[1])
        store.change("add", {"name": "Toma Brin", "text": "Bread."}, now=9)
        self.assertIn("key", store.change("restore", {"key": "player-9"})[1])
        got, _ = store.change("delete", {"key": "player-9"})   # the player's own: hidden, the row stays
        self.assertEqual(got["rows"], [])
        self.assertIn("key", store.change("delete", {"key": "player-9"})[1])
        self.assertIn("action", store.change("burn", {})[1])
        # every write sets updated_at (the module's fingerprint); the module reads 200 rows at most
        self.assertGreater(int(store.query("SELECT MAX(updated_at) FROM playerbots_coa_mind_legends")[0][0]), 1700000000)
        for i in range(legends.LISTED_MAX):
            store.query("INSERT INTO playerbots_coa_mind_legends VALUES ('s%d','N','','t','shipped','N','','t',1)" % i)
        self.assertIn("name", store.change("add", {"name": "One more", "text": "x"})[1])


if __name__ == "__main__":
    unittest.main()

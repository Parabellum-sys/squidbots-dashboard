"""IA Legends: the merge of the shipped list and the player's layer, the limits, the tombstones (made-up legends)."""
import json
import os
import tempfile
import unittest

from webapp import legends

SHIPPED = {"legends": [
    {"key": "aldo-rex", "name": "Aldo Rex", "aliases": ["Aldo"], "text": "Held the bridge alone for a whole night."},
    {"key": "mira-vale", "name": "Mira Vale", "aliases": [], "text": "Mapped every cave of the old coast."},
]}


def folder_with(shipped=SHIPPED):
    folder = tempfile.mkdtemp()
    if shipped is not None:
        with open(os.path.join(folder, legends.STORE["shipped"]), "w", encoding="utf-8") as handle:
            json.dump(shipped, handle)
    return folder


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
        # markup is kept as text (the page escapes it), never interpreted here
        self.assertEqual(legends.clean({"name": "<b>A</b>", "text": "x"})[0]["name"], "<b>A</b>")

    def test_key(self):
        self.assertEqual(legends.make_key("Élise d'Or"), "elise-d-or")
        self.assertEqual(legends.make_key("Aldo Rex", {"aldo-rex", "aldo-rex-2"}), "aldo-rex-3")
        self.assertEqual(legends.make_key("!!!"), "legend")


class LayerTest(unittest.TestCase):
    def test_edit_delete_restore(self):
        folder = folder_with()
        store = legends.Legends(folder, os.path.join(folder, "backups"))
        self.assertEqual(states(store.payload()), {"aldo-rex": "shipped", "mira-vale": "shipped"})
        got, errors = store.change("edit", {"key": "aldo-rex", "name": "Aldo Rex", "aliases": ["Aldo"], "text": "New text."}, now=5)
        self.assertIsNone(errors)
        row = [r for r in got["rows"] if r["key"] == "aldo-rex"][0]
        self.assertEqual((row["state"], row["text"], row["shipped"]["text"]), ("edited", "New text.", "Held the bridge alone for a whole night."))
        got, _ = store.change("delete", {"key": "mira-vale"}, now=6)
        self.assertEqual(states(got)["mira-vale"], "deleted")
        got, _ = store.change("restore", {"key": "aldo-rex"})
        self.assertEqual(states(got)["aldo-rex"], "shipped")
        self.assertTrue(os.listdir(os.path.join(folder, "backups")))
        # edited back to the shipped text: no player entry left
        store.change("edit", {"key": "mira-vale", "name": "Mira Vale", "aliases": [], "text": "Mapped every cave of the old coast."})
        self.assertEqual(legends.read_player(store.player_path), {})

    def test_update_never_undoes_the_player(self):
        folder = folder_with()
        store = legends.Legends(folder)
        store.change("edit", {"key": "aldo-rex", "name": "Aldo Rex", "aliases": [], "text": "Mine."})
        store.change("delete", {"key": "mira-vale"})
        got, _ = store.change("add", {"name": "Toma Brin", "aliases": "Toma", "text": "Baked bread for the whole camp."})
        self.assertEqual(states(got)["toma-brin"], "added")
        # an update ships new texts for both, and a new legend
        update = {"legends": SHIPPED["legends"] + [{"key": "sela-dorn", "name": "Sela Dorn", "text": "Tamed the storm."}]}
        update["legends"][0] = dict(update["legends"][0], text="Changed by the update.")
        with open(store.shipped_path, "w", encoding="utf-8") as handle:
            json.dump(update, handle)
        rows = {r["key"]: r for r in store.payload()["rows"]}
        self.assertEqual((rows["aldo-rex"]["state"], rows["aldo-rex"]["text"]), ("edited", "Mine."))
        self.assertEqual(rows["mira-vale"]["state"], "deleted")
        self.assertEqual((rows["sela-dorn"]["state"], rows["toma-brin"]["state"]), ("shipped", "added"))

    def test_errors_and_own_legend(self):
        store = legends.Legends(folder_with(None))
        self.assertEqual(store.payload()["rows"], [])
        self.assertIn("name", store.change("add", {"name": "", "text": "x"})[1])
        self.assertIn("key", store.change("edit", {"key": "nope", "name": "A", "text": "b"})[1])
        got, _ = store.change("add", {"name": "Toma Brin", "text": "Bread."})
        self.assertIn("key", store.change("restore", {"key": "toma-brin"})[1])
        got, _ = store.change("delete", {"key": "toma-brin"})   # the player's own: gone, nothing shipped to keep out
        self.assertEqual(got["rows"], [])
        self.assertIn("action", store.change("burn", {})[1])

    def test_bad_files(self):
        folder = folder_with({"legends": [{"key": "Bad Key", "name": "X", "text": "y"}, {"key": "ok", "name": "", "text": "y"}, "junk"]})
        with open(os.path.join(folder, legends.STORE["player"]), "w", encoding="utf-8") as handle:
            handle.write('{"legends": [{"key": "ok2", "state": "weird"}, 3]}')
        self.assertEqual(legends.Legends(folder).payload()["rows"], [])


if __name__ == "__main__":
    unittest.main()

"""What became of each epic (CoA Economy 3.4 item trail): webapp/trail.py and its place in Living world's loot card."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from webapp import trail  # noqa: E402

T = 1764300000


def item(at, bot, text):
    return json.dumps({"at": at, "kind": "item", "bot": bot, "text": text})


def other(at):
    return json.dumps({"at": at, "kind": "guild", "bot": "Kael", "text": "founded <Dawn>"})


class ParseTest(unittest.TestCase):
    def test_fields_and_name_last(self):
        self.assertEqual(trail.parse("step=sold id=2825 guid=4812345 copper=325000 by=player name=Bow of Searing Arrows"),
                         {"step": "sold", "guid": 4812345, "id": 2825, "copper": 325000, "by": "player", "q": None,
                          "name": "Bow of Searing Arrows"})
        # q= before name= (rares followed), and a field the dashboard does not know yet: ignored
        got = trail.parse("step=listed id=9 guid=2 copper=5 by=- later=x q=3 name=Blue Cloak")
        self.assertEqual((got["q"], got["name"], got["step"]), (3, "Blue Cloak", "listed"))
        self.assertIsNone(trail.parse("step=listed id=9 guid=2 copper=5 by=- q=x name=A")["q"])
        self.assertEqual(trail.parse("step=equipped id=2825 guid=1 copper=0 by=- name=Bow")["by"], None)
        self.assertEqual(trail.parse("step=unworn id=2164 guid=5154778 copper=0 by=- q=4 name=Gut Ripper")["step"], "unworn")
        for bad in ("", "step=sold id=x guid=1 name=A", "step=stolen id=1 guid=1 name=A", "id=1 guid=1 name=A"):
            self.assertIsNone(trail.parse(bad), bad)


class TrailTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = os.path.join(self.folder, "events.jsonl")
        self.store = os.path.join(self.folder, "vivant-trail.json")

    def write(self, lines, name="events.jsonl", mode="w"):
        with open(os.path.join(self.folder, name), mode, encoding="utf-8", newline="\n") as handle:
            handle.write("".join(line + "\n" for line in lines))

    def test_steps_kept_and_read_on(self):
        self.write([other(T), item(T + 1, "Bollaine", "step=looted id=2825 guid=7 copper=0 by=- name=Bow of Searing Arrows"),
                    item(T + 60, "Bollaine", "step=listed id=2825 guid=7 copper=400000 by=- name=Bow of Searing Arrows")])
        items = trail.ItemTrail(self.store).read(self.folder, now=T + 100)
        self.assertEqual((items[7]["step"], items[7]["copper"], items[7]["looted"], items[7]["bot"]), ("listed", 400000, T + 1, "Bollaine"))
        # a new reader takes the store, then reads on from where it stopped: only the new line
        self.write([item(T + 3600, "Bollaine", "step=sold id=2825 guid=7 copper=325000 by=player name=Bow of Searing Arrows")], mode="a")
        again = trail.ItemTrail(self.store)
        self.assertEqual(again.items[7]["step"], "listed")
        self.assertEqual(again.read(self.folder, now=T + 3700)[7], {"id": 2825, "bot": "Bollaine", "looted": T + 1, "step": "sold",
                                                                     "at": T + 3600, "copper": 325000, "by": "player"})

    def test_turn_over(self):
        self.write([item(T, "Bollaine", "step=looted id=1 guid=1 copper=0 by=- name=A")])
        reader = trail.ItemTrail(self.store)
        reader.read(self.folder, now=T)
        # the module adds a line, then turns the file over (events.jsonl -> events.jsonl.1) and starts a new one
        self.write([item(T + 5, "Bollaine", "step=equipped id=1 guid=1 copper=0 by=- name=A")], mode="a")
        os.replace(self.path, self.path + ".1")
        self.write([item(T + 9, "Kael", "step=looted id=2 guid=2 copper=0 by=- name=B")])
        items = reader.read(self.folder, now=T + 10)
        self.assertEqual((items[1]["step"], items[2]["step"]), ("equipped", "looted"))

    def test_repeated_steps(self):
        """A second "equipped" (a login) or "vendor" for the same guid: one trail, the newest step wins, no error."""
        self.write([item(T, "Kael", "step=looted id=5 guid=9 copper=0 by=- name=E"),
                    item(T + 10, "Kael", "step=equipped id=5 guid=9 copper=0 by=- name=E"),
                    item(T + 900, "Kael", "step=equipped id=5 guid=9 copper=0 by=- name=E"),
                    item(T + 2000, "Kael", "step=vendor id=5 guid=9 copper=1500 by=- name=E"),
                    item(T + 2001, "Kael", "step=vendor id=5 guid=9 copper=1600 by=- name=E")])
        items = trail.ItemTrail(self.store).read(self.folder, now=T + 3000)
        self.assertEqual(list(items), [9])
        self.assertEqual((items[9]["step"], items[9]["copper"], items[9]["looted"]), ("vendor", 1600, T))
        got = trail.fates([{"bot": "Kael", "itemId": 5, "ts": T, "quality": 4}], items, T, {5: 2})
        self.assertEqual(got[0]["step"], "vendor")

    def test_no_item_lines(self):
        """A module before 3.4: events.jsonl without kind "item", or no file at all: nothing, no badge."""
        self.write([other(T), other(T + 1)])
        reader = trail.ItemTrail(self.store)
        self.assertEqual(reader.read(self.folder, now=T), {})
        self.assertIsNone(reader.since)
        self.assertEqual(trail.ItemTrail(os.path.join(self.folder, "x.json")).read(os.path.join(self.folder, "none")), {})
        self.assertEqual(trail.fates([{"bot": "Kael", "itemId": 2825, "ts": T, "quality": 4}], {}, None, {2825: 2}), {})

    def test_badges(self):
        items = {7: {"id": 2825, "bot": "Bollaine", "looted": T + 2, "step": "sold", "at": T + 3600, "copper": 325000, "by": "ahbot"},
                 8: {"id": 2825, "bot": "Bollaine", "looted": T + 900, "step": "looted", "at": T + 900, "copper": 0, "by": None}}
        rows = [{"bot": "Bollaine", "itemId": 2825, "ts": T + 901, "quality": 4},     # the second bow, newest first
                {"bot": "Bollaine", "itemId": 2825, "ts": T, "quality": 4},
                {"bot": "Kael", "itemId": 9000, "ts": T + 50, "quality": 4},          # epic BoE, no trail: unknown
                {"bot": "Kael", "itemId": 9001, "ts": T + 50, "quality": 4},          # bound on pickup: no badge
                {"bot": "Kael", "itemId": 9000, "ts": T - 999, "quality": 4},         # before the module followed: no badge
                {"bot": "Kael", "itemId": 9002, "ts": T + 50, "quality": 3}]          # a rare: no badge
        got = trail.fates(rows, items, T, {2825: 2, 9000: 2, 9001: 1, 9002: 2})
        self.assertEqual(got[0], {"step": "looted", "at": T + 900, "copper": 0, "by": None})
        self.assertEqual(got[1], {"step": "sold", "at": T + 3600, "copper": 325000, "by": "ahbot"})
        self.assertEqual(got[2], {"step": "unknown"})
        self.assertEqual(sorted(got), [0, 1, 2])


class RaresTest(unittest.TestCase):
    """ItemTrail.MinQuality 3: the rares bound when equipped are followed too, with q= in the line."""

    def test_summary_and_unknown(self):
        folder = tempfile.mkdtemp()
        lines = [item(T, "Kael", "step=looted id=100 guid=1 copper=0 by=- q=3 name=Blue"),
                 item(T + 9, "Kael", "step=sold id=100 guid=1 copper=5000 by=player q=3 name=Blue"),
                 item(T + 1, "Kael", "step=looted id=101 guid=2 copper=0 by=- q=3 name=Blue 2"),
                 item(T + 8, "Kael", "step=disenchanted id=101 guid=2 copper=0 by=- q=3 name=Blue 2"),
                 item(T + 2, "Ana", "step=looted id=200 guid=3 copper=0 by=- q=4 name=Purple"),
                 item(T + 7, "Ana", "step=vendor id=200 guid=3 copper=9000 by=- q=4 name=Purple"),
                 item(T + 3, "Ana", "step=looted id=300 guid=4 copper=0 by=- name=Old line"),       # no q=: item_template
                 item(T + 4, "Ana", "step=sold id=300 guid=4 copper=7000 by=ahbot name=Old line"),
                 item(T + 5, "Ana", "step=looted id=400 guid=5 copper=0 by=- name=Unknown quality")]
        with open(os.path.join(folder, "events.jsonl"), "w", encoding="utf-8", newline="\n") as handle:
            handle.write("".join(line + "\n" for line in lines))
        items = trail.ItemTrail(os.path.join(folder, "t.json")).read(folder, now=T + 10)
        self.assertEqual(trail.summary(items, {300: 4}),
                         {"3": {"sold": {"n": 1, "copper": 5000}, "disenchanted": {"n": 1, "copper": 0}},
                          "4": {"vendor": {"n": 1, "copper": 9000}, "sold": {"n": 1, "copper": 7000}}})
        self.assertEqual(trail.lowest(items), 3)
        # a rare BoE found while rares are followed, with no trail: unknown; before (epics only): no badge
        rare = [{"bot": "Kael", "itemId": 500, "ts": T + 6, "quality": 3}]
        self.assertEqual(trail.fates(rare, items, T, {500: 2}), {0: {"step": "unknown"}})
        epics_only = {k: dict(v, q=4) for k, v in items.items()}
        self.assertEqual(trail.fates(rare, epics_only, T, {500: 2}), {})
        self.assertEqual(trail.lowest({}), 4)


class LivingWorldTest(unittest.TestCase):
    """The loot card through Vivant: badges when the module writes item lines, the same card as before without them,
    and the item lines kept out of the events journal."""

    def vivant(self, folder):
        from webapp import vivant
        reader = vivant.Vivant.__new__(vivant.Vivant)
        reader.dir, reader.query, reader.bonding, reader.quality = folder, None, {}, {}
        reader.trail = trail.ItemTrail(os.path.join(folder, "vivant-trail.json"))
        return reader

    def test_with_and_without_item_lines(self):
        folder = tempfile.mkdtemp()
        loot = {"log": True, "rows": [{"bot": "Bollaine", "itemId": 2825, "ts": T, "quality": 4, "where": "world"}]}
        with open(os.path.join(folder, "events.jsonl"), "w", encoding="utf-8") as handle:
            handle.write(other(T) + "\n")
        reader = self.vivant(folder)
        self.assertIs(reader._with_fates(loot, T), loot)                 # 3.4 and before: the card as it was
        self.assertEqual([e["kind"] for e in reader._events()], ["guild"])
        with open(os.path.join(folder, "events.jsonl"), "a", encoding="utf-8") as handle:
            handle.write(item(T + 1, "Bollaine", "step=equipped id=2825 guid=7 copper=0 by=- name=Bow") + "\n")
            handle.write(item(T, "Bollaine", "step=looted id=2825 guid=7 copper=0 by=- name=Bow") + "\n")
        got = reader._with_fates(loot, T + 10)
        self.assertEqual((got["trail"], got["rows"][0]["fate"]["step"]), (True, "equipped"))
        self.assertEqual(got["summary"], {})            # no q= and no database: the quality is not known
        self.assertNotIn("fate", loot["rows"][0])                       # the finds kept on disk stay as they are
        self.assertEqual([e["kind"] for e in reader._events()], ["guild"])     # item steps are badges, not journal lines


    def test_five_thousand_lines(self):
        """An events.jsonl of 5 000 lines, items and other kinds mixed: read at once, every step kept, the journal
        without item lines, a find tied to its trail, and a second reading that reads nothing again."""
        import time
        folder = tempfile.mkdtemp()
        lines, finds = [], []
        for i in range(5000):
            at = T + i
            if i % 5 == 0:
                lines.append(other(at))
            elif i % 5 == 1:
                lines.append(item(at, "Bot%d" % (i % 50), "step=looted id=%d guid=%d copper=0 by=- name=Item %d" % (9000 + i, i, i)))
                finds.append({"bot": "Bot%d" % (i % 50), "itemId": 9000 + i, "ts": at, "quality": 4, "where": "world"})
            else:
                guid = i - (i % 5) + 1
                step = ("listed", "sold", "equipped")[i % 5 - 2]
                lines.append(item(at, "Bot%d" % (guid % 50), "step=%s id=%d guid=%d copper=%d by=%s name=Item %d"
                                  % (step, 9000 + guid, guid, 1000 * i, "ahbot" if step == "sold" else "-", guid)))
        with open(os.path.join(folder, "events.jsonl"), "w", encoding="utf-8", newline="\n") as handle:
            handle.write("\n".join(lines) + "\n")
        reader = self.vivant(folder)
        started = time.time()
        got = reader._with_fates({"log": True, "rows": finds[::-1]}, T + 5000)
        self.assertLess(time.time() - started, 2.0)
        self.assertEqual(len(reader.trail.items), 1000)
        self.assertEqual({r["fate"]["step"] for r in got["rows"]}, {"equipped"})     # the last step of each item
        journal = reader._events()
        self.assertEqual((len(journal), {e["kind"] for e in journal}), (200, {"guild"}))
        at = reader.trail.at
        reader.trail.read(folder, T + 5000)
        self.assertEqual(reader.trail.at, at)

if __name__ == "__main__":
    unittest.main()

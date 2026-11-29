"""The Minds page (CoA Mind, CoA Bots 3.4): webapp/minds.py."""
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from webapp import minds  # noqa: E402


class UrlTest(unittest.TestCase):
    def test_http_only(self):
        self.assertEqual(minds.clean_url("http://127.0.0.1:11434/"), ("http://127.0.0.1:11434", None))
        self.assertEqual(minds.clean_url(" http://ollama.lan ")[0], "http://ollama.lan")
        for bad in ("https://127.0.0.1:11434", "http://user:pass@host:11434", "http://host:11434/api", "ftp://host", "host:11434",
                    "http://host:70000", ""):
            self.assertIsNone(minds.clean_url(bad)[0], bad)
        self.assertIn("https", minds.clean_url("https://x")[1])

    def test_local(self):
        self.assertTrue(minds.is_local("http://127.0.0.1:11434"))
        self.assertTrue(minds.is_local("http://localhost"))
        self.assertFalse(minds.is_local("http://203.0.113.10:11434"))

    def test_the_test_button(self):
        asked = []

        def opener(url, timeout):
            asked.append((url, timeout))
            return io.BytesIO(json.dumps({"models": [{"name": "qwen3:8b"}, {"name": "mistral-small:latest"}, {"x": 1}]}).encode())
        got = minds.test("http://203.0.113.10:11434/", opener=opener)
        self.assertEqual(asked[0][0], "http://203.0.113.10:11434/api/tags")
        self.assertEqual((got["ok"], got["models"], got["local"]), (True, ["mistral-small:latest", "qwen3:8b"], False))

        def down(url, timeout):
            raise urllib.error.URLError("refused")
        self.assertFalse(minds.test("http://127.0.0.1:11434", opener=down)["ok"])
        self.assertFalse(minds.test("https://127.0.0.1:11434", opener=opener)["ok"])     # never asked: the module refuses https
        self.assertEqual(len(asked), 1)


class SettingsTest(unittest.TestCase):
    def test_bounds_and_kinds(self):
        self.assertEqual(minds.checked("AiPlayerbot.CoaMind.Workers", "9"), ("4", None))
        self.assertEqual(minds.checked("AiPlayerbot.CoaMind.KeepAliveMinutes", "0"), ("1", None))
        self.assertEqual(minds.checked("AiPlayerbot.CoaMind.Model", "gemma3n:e4b"), ('"gemma3n:e4b"', None))
        self.assertEqual(minds.checked("AiPlayerbot.CoaMind.TimeoutMs", "5"), ("1000", None))
        self.assertEqual(minds.checked("AiPlayerbot.CoaMind.Temperature", "0.70"), ("0.7", None))
        self.assertEqual(minds.checked("AiPlayerbot.CoaMind.Url", "http://h:1/"), ('"http://h:1"', None))
        self.assertEqual(minds.checked("AiPlayerbot.CoaMind.Model", "qwen3:8b"), ('"qwen3:8b"', None))
        self.assertEqual(minds.checked("AiPlayerbot.CoaMind.Model", ""), ('""', None))
        for key, value in (("AiPlayerbot.CoaMind.Enable", "2"), ("AiPlayerbot.CoaMind.Url", "https://h"),
                           ("AiPlayerbot.CoaMind.Model", 'a"b'), ("AiPlayerbot.CoaMind.Workers", "x"), ("Other.Key", "1")):
            self.assertIsNone(minds.checked(key, value)[0], key)
        self.assertEqual(len(minds.KEYS), 14)
        self.assertEqual(minds.BY_KEY["AiPlayerbot.CoaMind.Enable"][2], "0")      # off unless the player turns it on
        self.assertEqual(minds.BY_KEY["AiPlayerbot.CoaMind.Model"][2], "gemma3n:e4b")   # contract 317fed55: 8 to 12 GB cards

    def test_write_in_place_and_add_the_missing(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "playerbots.conf")
        with open(path, "w", newline="") as handle:
            handle.write("AiPlayerbot.Enabled = 1\r\nAiPlayerbot.CoaMind.Enable = 0\r\n")
        self.assertEqual(minds.read_settings(folder)["settings"][0]["present"], True)
        self.assertEqual(minds.read_settings(folder)["settings"][1]["value"], "http://127.0.0.1:11434")    # the default
        written, backup, errors = minds.write_settings(folder, {"AiPlayerbot.CoaMind.Enable": "1",
                                                                "AiPlayerbot.CoaMind.Url": "http://198.51.100.2:11434"},
                                                       os.path.join(folder, "backups"))
        self.assertEqual(errors, {})
        self.assertTrue(os.path.exists(backup))
        text = open(path, newline="").read()
        self.assertIn("AiPlayerbot.CoaMind.Enable = 1\r\n", text)
        self.assertIn('AiPlayerbot.CoaMind.Url = "http://198.51.100.2:11434"\r\n', text)       # added, in the file's line ends
        self.assertEqual(text.count("CoaMind.Url"), 1)
        rows = {r["key"]: r["value"] for r in minds.read_settings(folder)["settings"]}
        self.assertEqual(rows["AiPlayerbot.CoaMind.Url"], "http://198.51.100.2:11434")
        # one refused value: nothing written
        before = open(path, newline="").read()
        self.assertTrue(minds.write_settings(folder, {"AiPlayerbot.CoaMind.Enable": "0", "AiPlayerbot.CoaMind.Url": "https://x"},
                                             os.path.join(folder, "backups"))[2])
        self.assertEqual(open(path, newline="").read(), before)


class StateAndMemoryTest(unittest.TestCase):
    def test_state_file(self):
        state = {"at": 1000, "enable": True, "reachable": True, "answers": 4, "log": [], "secret": 1}
        self.assertEqual(minds.status(state, now=1020)["answers"], 4)
        self.assertNotIn("secret", minds.status(state, now=1020))
        self.assertIsNone(minds.status(state, now=1031))          # older than 30 s
        # module ad25f706 and later: "filters" inside "fallback"; before it, numbers only
        new = dict(state, fallback={"timeout": 0, "http": 0, "filter": 1, "filters": {"interdit": 1}, "queue": 0, "later": "x"})
        got = minds.status(new, now=1020)
        self.assertEqual(got["fallback"], {"timeout": 0, "http": 0, "filter": 1, "queue": 0})
        self.assertEqual(got["filters"], {"interdit": 1})
        self.assertEqual(sum(got["fallback"].values()), 1)
        old = minds.status(dict(state, fallback={"timeout": 2, "http": 0, "filter": 3, "queue": 1}), now=1020)
        self.assertEqual((sum(old["fallback"].values()), old["filters"]), (6, {}))
        self.assertNotIn("filters", minds.status(state, now=1020))       # no fallback at all: nothing added
        self.assertIsNone(minds.status(None))

    def test_memory_read_only(self):
        asked = []

        def query(sql):
            asked.append(sql)
            return [["7", "Bollaine", "3", "Thechicken", "4", "1764300000", "likes fishing", '["a mage", "from Goldshire"]',
                     '["dungeon:Deadmines", "order:[Runecloth Bag]", "rez"]'],
                    ["8", "Kael", "3", "Thechicken", "0", "1764299000", "", "[]", "not json"]]
        got = minds.memory(query, {"playerbots": "acore_playerbots", "characters": "acore_characters"}, 1764300100, 30, "Thechicken")
        self.assertEqual(got["rows"][0], {"bot": "Bollaine", "player": "Thechicken", "met": 4, "last": 1764300000,
                                          "summary": "likes fishing", "facts": ["a mage", "from Goldshire"],
                                          "events": [{"kind": "dungeon", "detail": "Deadmines"},
                                                     {"kind": "order", "detail": "[Runecloth Bag]"}, {"kind": "rez", "detail": ""}]})
        self.assertEqual((got["rows"][1]["met"], got["rows"][1]["events"]), (0, []))      # crossed, never talked
        self.assertTrue(asked[0].startswith("SELECT"))
        self.assertIn("m.last >= %d" % (1764300100 - 30 * 86400), asked[0])
        self.assertIn("ORDER BY m.last DESC LIMIT 51", asked[0])
        self.assertIn("p.name = 'Thechicken'", asked[0])
        self.assertFalse(minds.memory(query, {"playerbots": "p", "characters": "c"}, 0, 30, "x' OR 1=1")["rows"])
        self.assertEqual(len(asked), 1)

    def test_forget_line(self):
        self.assertEqual(minds.forget_line("Thechicken"), ".coamind forget Thechicken")
        self.assertEqual(minds.forget_line("Thechicken", "Bollaine"), ".coamind forget Thechicken Bollaine")
        self.assertEqual(minds.forget_line("Éloïse"), ".coamind forget Éloïse")
        for bad in ("", "a", "Thechicken\n.server shutdown", "x y", "Bob1"):
            with self.assertRaises(ValueError):
                minds.forget_line(bad)


class MindFileTest(unittest.TestCase):
    """mind.json as the module writes it, read through Vivant._read and minds.status, as GET /api/minds does."""

    def reader(self, folder):
        from webapp import vivant
        import threading
        reader = vivant.Vivant.__new__(vivant.Vivant)
        reader.dir, reader.cache, reader.lock = folder, {}, threading.Lock()
        reader.wanted, reader.watched, reader.topics_written = {}, 0, []
        return reader

    def write(self, folder, doc):
        with open(os.path.join(folder, "mind.json"), "w", encoding="utf-8") as handle:
            json.dump(doc, handle)

    def test_bare_file_of_the_module(self):
        import time
        folder = tempfile.mkdtemp()
        now = int(time.time())
        # the shape CoaMind.cpp writes (exe 8360173e, e2e run of 29/11): no "schema", no "data"
        self.write(folder, {"at": now, "enable": True, "url": "http://203.0.113.10:11434", "model": "gemma3n:e4b",
                            "reachable": True, "models": ["gemma3n:e4b"], "pingMs": 22, "lastError": "", "p50": 600,
                            "p95": 900, "queued": 0, "refused": 0, "answers": 3,
                            "fallback": {"timeout": 0, "http": 0, "filter": 0, "queue": 0},
                            "forgets": 0, "talks": 1, "memories": 2, "memoryDays": 30, "log": []})
        reader = self.reader(folder)
        got = minds.status(reader.mind())
        self.assertIsNotNone(got)
        self.assertEqual((got["model"], got["reachable"], got["answers"], got["pingMs"]), ("gemma3n:e4b", True, 3, 22))
        with open(os.path.join(folder, "watch.json"), encoding="utf-8") as handle:
            self.assertIn("mind", json.load(handle)["topics"])

    def test_envelope_still_read(self):
        import time
        folder = tempfile.mkdtemp()
        now = int(time.time())
        self.write(folder, {"schema": "squidbot.mind/1", "at": now, "every": 10, "data": {"enable": True, "answers": 5}})
        got = minds.status(self.reader(folder).mind())
        self.assertEqual((got["at"], got["answers"]), (now, 5))
        self.write(folder, {"schema": "squidbot.mind/2", "at": now, "data": {}})
        reader = self.reader(folder)
        self.assertIn("error", reader.mind())
        self.assertIsNone(minds.status(reader.mind()))


if __name__ == "__main__":
    unittest.main()

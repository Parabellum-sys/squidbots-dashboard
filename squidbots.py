"""
squidbots.py - a local dashboard for the bots of a Conquest of Azeroth server.

Serves a small web page on http://localhost:8088, reachable from this machine only:
  /            the page (index.html)
  /api/stats   the figures as JSON, worked out again at most every 20 seconds

The figures come from the server database, so they follow how often characters are saved
(PlayerSaveInterval, 15 minutes by default) rather than every kill as it happens.
"""
import datetime
import glob
import hashlib
import http.server
import json
import os
import re
import struct
import subprocess
import threading
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
# Optional dashboard.json next to this file: {"repack": ..., "publishDir": ..., "uptimeSince": ...}.
# A second instance for another server can also set "mysqlArgs" (mysql.exe arguments instead of the repack's root
# login), "coaLog", "crashesDir" and "worldserverPath" (the worldserver.exe it follows), plus "port".
# "countFrom" ("YYYY-MM-DD HH:MM:SS") makes every figure start there instead of at the bots' creation: kills and
# quests since then, bot actions and crashes since then (a test run on a server that already has old bots).
# Without it the dashboard expects to sit in <repack>\Dashboard and publishes nothing.
SETTINGS_FILE = os.path.join(HERE, "dashboard.json")
SETTINGS = json.load(open(SETTINGS_FILE, encoding="utf-8-sig")) if os.path.exists(SETTINGS_FILE) else {}
# Paths written with forward slashes ("C:/server/...") are fine in JSON: make them Windows paths, or the worldserver
# the monitor follows is never matched against the running process and the realm shows as stopped.
for _key in ("repack", "worldserverPath", "coaLog", "chatLog", "lootLog", "crashesDir", "dbcDir", "incidentsLog", "gameClient",
             "configDir", "botStatusFile", "squidbotDir", "publishDir", "mysqlExe"):
    if isinstance(SETTINGS.get(_key), str) and SETTINGS[_key]:
        SETTINGS[_key] = os.path.normpath(SETTINGS[_key])
# Optional build.json next to this file: which core and which pull requests this server is running.
# Only a test realm has one; without it the page is exactly what it always was.
BUILD_FILE = os.path.join(HERE, "build.json")

# By absolute path: a scheduled task or a service runs with a thin PATH, where "powershell" alone is
# not found and every lookup fails with "the system cannot find the file specified".
POWERSHELL = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                          "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
if not os.path.exists(POWERSHELL):
    POWERSHELL = "powershell"
def find_repack():
    # <repack>\Dashboard, <repack>\CoA-Bots\Dashboard or <repack>\CoA-Bots\Tools\Dashboard: the first
    # parent holding the repack settings.
    folder = os.path.dirname(HERE)
    for _ in range(4):
        if os.path.exists(os.path.join(folder, "Settings", "database.json")):
            return folder
        folder = os.path.dirname(folder)
    return os.path.dirname(HERE)


ROOT = SETTINGS.get("repack") or find_repack()
BUILDS = os.path.join(HERE, "coa-level-builds.json")
PORT = int(os.environ.get("COA_DASHBOARD_PORT") or SETTINGS.get("port") or 8088)

# Bot settings the dashboard can edit. The .conf files are read by the server at
# startup, so editing them while it is stopped is the simplest way to configure a
# realm: no reload, no restart beyond the one you were going to do anyway.
#
# The repack runs this with its bundled Python, which is an embedded distribution:
# python3xx._pth takes full control of sys.path and the script's own directory is
# never added, so a plain "import botconfig" fails there. Add it explicitly.
import sys

if HERE not in sys.path:
    sys.path.insert(0, HERE)
import botconfig
from webapp import altrp, gm, legends, market, minds, monitor, procinfo, ra, realms, vivant


def find_config_dir():
    # The bots server keeps its own module configs; prefer those, fall back to the
    # base server's so a repack without CoA-Bots still gets a usable panel.
    for bots in (True, False):
        folder = botconfig.config_dir(ROOT, bots=bots)
        if os.path.isdir(folder):
            return folder
    return botconfig.config_dir(ROOT, bots=True)


CONFIG_DIR = SETTINGS.get("configDir") or find_config_dir()
CONFIG_BACKUPS = os.path.join(HERE, "config-backups")
STATIC_TYPES = {".css": "text/css; charset=utf-8", ".js": "application/javascript; charset=utf-8",
                ".woff2": "font/woff2"}
# The game databases. A second realm on the same MySQL (a test realm, say) names its own in
# dashboard.json: {"databases": {"auth": "dev_auth", "characters": "dev_characters", "world": "dev_world"}}.
DB = dict({"auth": "acore_auth", "characters": "acore_characters", "world": "acore_world"},
          **(SETTINGS.get("databases") or {}))
for _name in DB.values():
    if not re.match(r"^[A-Za-z0-9_]+$", _name):
        raise SystemExit("dashboard.json: %r is not a database name" % _name)
CACHE_SECONDS = 20
HISTORY_EVERY = 10 * 60        # one point every 10 minutes
HISTORY_KEEP = 7 * 24 * 3600   # a week of points
# Experience of every bot, once an hour, to work out who gains the most over a day.
XP_EVERY = 3600
XP_KEEP = 25 * 3600
# Optional public copy: a folder a web server serves, on a NAS or anywhere else. The dashboard only
# writes files there, so nothing on this machine is reachable from outside. Unset: no copy.
PUBLISH_DIR = SETTINGS.get("publishDir")
# Optional: the public page on the local network too ("lanPort": 8089), for another PC of the house.
# It is the public copy, read-only: no settings, no real players' chat, no paths.
LAN_PORT = int(SETTINGS.get("lanPort") or 0)
LAN_LISTEN = SETTINGS.get("lanListen") or "0.0.0.0"     # every network card; or one address of this PC
PUBLISH_EVERY = 60
# Usage report of the CoA bot actions, written by the worldserver every 10 minutes (counts since its start).
COA_LOG = SETTINGS.get("coaLog") or os.path.join(ROOT, "Core", "Logs", "CoaBots.log")
USAGE_RE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) coa usage since start \(cast/tried\): (.*)$")
# Chat of the players and the bots, written by the worldserver when ChatLog.Enable = 1 and the
# chat.* loggers point at a Chat.log appender. Absent: the dashboard simply shows no talkers.
CHAT_LOG = SETTINGS.get("chatLog") or os.path.join(os.path.dirname(COA_LOG), "Chat.log")
# A name is one word, or two since Conquest of Azeroth's bots carry a surname ("Ilene Bot"): it ends
# where the verb (says, tells, whisper...) begins.
CHAT_RE = re.compile(r"^(?:(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\s+)?Player (.+?) (?=(?:says|yells|emotes|whisper|tells|sends)\b)(.*)$")
CHAT_TAIL = 16 * 1024 * 1024   # only the end of the file is read: a day of chat is far smaller
SPELLS_RE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) coa (interrupt|dispel) spells: (.*)$")
COUNT_RE = re.compile(r"([a-z ]+?) (\d+)/(\d+)")
SPELL_RE = re.compile(r"\s*([^,]+?) \((\d+)\) x(\d+)")  # entries are separated by ", "


def action_usage(hours=24, path=None):
    """Casts and tries of each bot action over the last `hours`, from CoaBots.log.

    Counts in the log restart at every worldserver start: the gain between two reports of the
    same run is added up, and a report whose counts went down starts a new run.
    """
    path = path or COA_LOG
    if not os.path.exists(path):
        return None
    since = time.time() - hours * 3600
    totals, previous, first = {}, None, None
    runs, spells = [], {}
    for raw in open(path, encoding="utf-8", errors="replace"):
        line = raw.strip()
        match = USAGE_RE.match(line)
        if match:
            stamp = time.mktime(time.strptime(match.group(1), "%Y-%m-%d %H:%M:%S"))
            counts = {name.strip(): (int(cast), int(tried)) for name, cast, tried in COUNT_RE.findall(match.group(2))}
            restarted = previous is None or any(counts.get(name, (0, 0))[1] < tried
                                                for name, (_, tried) in previous.items())
            if restarted and spells:
                runs.append(spells)
                spells = {}
            if stamp >= since:
                first = first or stamp
                for name, (cast, tried) in counts.items():
                    base_cast, base_tried = (0, 0) if restarted else previous.get(name, (0, 0))
                    total = totals.setdefault(name, [0, 0])
                    total[0] += max(0, cast - base_cast)
                    total[1] += max(0, tried - base_tried)
            previous = counts
            continue
        match = SPELLS_RE.match(line)
        if match and time.mktime(time.strptime(match.group(1), "%Y-%m-%d %H:%M:%S")) >= since:
            # The latest list of a run holds that run's totals.
            spells[match.group(2)] = {name: int(n) for name, _, n in SPELL_RE.findall(match.group(3))}
    if spells:
        runs.append(spells)

    def top(kind):
        merged = {}
        for run in runs:
            for name, n in run.get(kind, {}).items():
                merged[name] = merged.get(name, 0) + n
        return [{"name": name, "count": n} for name, n in sorted(merged.items(), key=lambda kv: kv[1], reverse=True)[:8]]

    return {
        "hours": hours,
        "since": round(first) if first else None,
        "rows": [{"key": name, "cast": cast, "tried": tried} for name, (cast, tried) in totals.items()],
        "interrupts": top("interrupt"),
        "dispels": top("dispel"),
    }

def chat_stats(hours=24, limit=12, bots=None, path=None):
    """Who talked and how much over the last `hours`, from Chat.log.

    With `bots` (a set of bot names), "bots" holds the same tally restricted to lines those bots said:
    that is the only part the public copy may carry, since real players are never published.

    Lines look like "Player Name says (language 0): ..." or "Player Name tells channel Zone: ...".
    A line with no date is kept: the appender writes one, and an old file simply reads as recent.
    """
    path = path or CHAT_LOG
    if not os.path.exists(path):
        return None
    since = time.time() - hours * 3600
    tallies = {"all": ({}, {}), "bots": ({}, {})}
    first = None
    with open(path, "rb") as handle:
        handle.seek(0, os.SEEK_END)
        handle.seek(max(0, handle.tell() - CHAT_TAIL))
        raw = handle.read().decode("utf-8", "replace")
    for line in raw.splitlines()[1:]:               # the first line may be cut in half
        match = CHAT_RE.match(line.strip())
        if not match:
            continue
        stamp, name, rest = match.groups()
        if stamp:
            when = time.mktime(time.strptime(stamp, "%Y-%m-%d %H:%M:%S"))
            if when < since:
                continue
            first = when if first is None else min(first, when)
        kind = ("channel" if rest.startswith("tells channel ") else "whisper" if rest.startswith("tells ")
                else "say" if rest.startswith("says") else "yell" if rest.startswith("yells")
                else "emote" if rest.startswith("emotes") else "group")
        for scope in ("all", "bots") if bots is not None and name in bots else ("all",):
            talkers, kinds = tallies[scope]
            talker = talkers.setdefault(name, {"name": name, "messages": 0, "channel": 0})
            talker["messages"] += 1
            if kind == "channel":
                talker["channel"] += 1
            kinds[kind] = kinds.get(kind, 0) + 1

    def summary(talkers, kinds):
        ordered = sorted(talkers.values(), key=lambda t: t["messages"], reverse=True)
        return {
            "hours": hours,
            "since": round(first) if first else None,
            "messages": sum(kinds.values()),
            "talkers": len(talkers),
            "kinds": [{"kind": k, "count": n} for k, n in sorted(kinds.items(), key=lambda kv: kv[1], reverse=True)],
            "top": ordered[:limit],
        }
    out = summary(*tallies["all"])
    if bots is not None:
        out["bots"] = summary(*tallies["bots"])
    return out


# The live chat feed. Formats, after the appender's "YYYY-MM-DD HH:MM:SS " prefix:
#   AzerothCore chat_log.cpp (only with ChatLog.Enable = 1 and the chat.* loggers on the Chat appender):
#     Player A says (language 0): ...          Player A yells (language 0): ...
#     Player A emotes (language 0): ...        Player A whisper B: ...
#     Player A tells party with leader B: ...  (also raid, bg; "Leader player A ..." for the leader;
#                                               "Player A sends raid warning raid with leader B: ...")
#     Player A tells guild "Name": ...         Player A tells guild.officer "Name": ...
#     Player A tells channel General - Elwynn Forest: ...
#   mod-bot-minds off-screen conversations (playerbots.chat):
#     Player A says to B: ...
CHAT_KINDS = ("say", "yell", "whisper", "party", "guild", "channel", "offscreen", "other")
CHAT_LINE_RE = re.compile(r"^(?:(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\s+)?(?:Leader player|Player) (.+?) (?=(?:says|yells|emotes|whisper|tells|sends)\b)(.+)$")
CHAT_FORMS = [
    # (pattern on the rest of the line, kind, channel: fixed text or a function of the match)
    (re.compile(r"^says to ([^:]+?): (.*)$"), "offscreen", None),
    (re.compile(r"^says \(language \d+\): (.*)$"), "say", None),
    (re.compile(r"^yells \(language \d+\): (.*)$"), "yell", None),
    (re.compile(r"^emotes \(language \d+\): (.*)$"), "other", "emote"),
    (re.compile(r"^whisper ([^:]+?): (.*)$"), "whisper", None),
    (re.compile(r"^tells (party|raid|bg) with leader [^:]+?: (.*)$"), "party", lambda m: m.group(1)),
    (re.compile(r"^sends raid warning raid with leader [^:]+?: (.*)$"), "party", "raid warning"),
    (re.compile(r'^tells guild "(.*?)": (.*)$'), "guild", lambda m: m.group(1)),
    (re.compile(r'^tells guild\.officer "(.*?)": (.*)$'), "guild", lambda m: m.group(1) + " officers"),
    (re.compile(r"^tells channel ([^:]+): (.*)$"), "channel", lambda m: m.group(1)),
    (re.compile(r"^tells ([^:]+?): (.*)$"), "whisper", None),     # older cores' whisper form
]
CHAT_FIRST_READ = 2 * 1024 * 1024
# The client's link and colour codes: "|cffffff00|Hquest:123:4|h[Name]|h|r" reads "[Name]".
CHAT_CODES_RE = re.compile(r"\|c[0-9a-fA-F]{8}|\|r|\|H[^|]*\|h|\|h")


def parse_chat_line(line):
    """One Chat.log line as {"at", "speaker", "kind", "channel", "target", "text"}, or None.

    "at" is None for a line with no date; a line that is not somebody talking (a message that ran
    over a newline, anything else) is None.
    """
    match = CHAT_LINE_RE.match(line.strip())
    if not match:
        return None
    stamp, speaker, rest = match.groups()
    entry = {"at": stamp, "speaker": speaker, "kind": "other", "channel": None, "target": None, "text": rest}
    for pattern, kind, channel in CHAT_FORMS:
        form = pattern.match(rest)
        if not form:
            continue
        entry["kind"] = kind
        entry["text"] = form.group(form.lastindex)
        if kind in ("offscreen", "whisper"):
            entry["target"] = form.group(1)
        if channel is not None:
            entry["channel"] = channel(form) if callable(channel) else channel
        break
    entry["text"] = CHAT_CODES_RE.sub("", entry["text"])
    return entry


def chat_filter(kind=None, q=None, bot=None):
    """A test on parsed lines: `kind` one kind or several joined by commas, `q` a case-insensitive
    search on speaker, target and text, `bot` lines said by that character or to it."""
    kinds = {k.strip().lower() for k in kind.split(",") if k.strip()} if kind else None
    wanted = q.strip().lower() if q and q.strip() else None
    who = bot.strip().lower() if bot and bot.strip() else None

    def keep(entry):
        if kinds is not None and entry["kind"] not in kinds:
            return False
        if who and who not in (entry["speaker"].lower(), (entry["target"] or "").lower()):
            return False
        if wanted and not any(wanted in (entry[key] or "").lower() for key in ("speaker", "target", "text")):
            return False
        return True
    return keep


def read_chat_tail(path, limit=100, keep=None, start=CHAT_FIRST_READ, cap=CHAT_TAIL):
    """The last `limit` lines of the chat log that pass `keep`, newest first.

    Only the end of the file is read: `start` bytes first, doubled while too few lines match,
    never more than `cap`. A line the window cuts in half is left out.
    """
    if not os.path.exists(path):
        return []
    with open(path, "rb") as handle:
        handle.seek(0, os.SEEK_END)
        size = handle.tell()
        window = min(start, cap)
        while True:
            window = min(window, size, cap)
            handle.seek(size - window)
            lines = handle.read(window).decode("utf-8", "replace").splitlines()
            if window < size:
                lines = lines[1:]                  # the first line may be cut in half
            found = []
            for line in reversed(lines):
                entry = parse_chat_line(line)
                if entry and (keep is None or keep(entry)):
                    found.append(entry)
                    if len(found) >= limit:
                        return found
            if window >= size or window >= cap:
                return found
            window *= 2


def chat_feed(limit=100, kind=None, q=None, bot=None, path=None):
    """GET /api/chat: the newest chat lines, filtered, at most 500."""
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = 100
    limit = max(1, min(500, limit))
    return {"lines": read_chat_tail(path or CHAT_LOG, limit, chat_filter(kind, q, bot))}


# Zone names, from the worldserver's own AreaTable.dbc: characters.zone holds an area id.
DBC_DIR = SETTINGS.get("dbcDir") or next(
    (p for p in (os.path.join(ROOT, "data", "dbc"), os.path.join(ROOT, "Core", "data", "dbc")) if os.path.isdir(p)),
    os.path.join(ROOT, "Core", "data", "dbc"))


def zone_names():
    path = os.path.join(DBC_DIR, "AreaTable.dbc")
    if not os.path.exists(path):
        return {}
    raw = open(path, "rb").read()
    magic, records, fields, size, _ = struct.unpack("<4siiii", raw[:20])
    if magic != b"WDBC" or fields < 12:
        return {}
    body, block = raw[20:20 + records * size], raw[20 + records * size:]
    names = {}
    for i in range(records):
        row = struct.unpack_from("<%dI" % fields, body, i * size)
        end = block.index(b"\0", row[11])          # field 11 is the English name
        name = block[row[11]:end].decode("utf-8", "replace")
        if name:
            names[row[0]] = name
    return names


# Rare finds, written by the bot module when worldserver.conf points "playerbots.loot" at an appender.
LOOT_LOG = SETTINGS.get("lootLog") or os.path.join(os.path.dirname(COA_LOG), "BotLoot.log")
LOOT_RE = vivant.LOOT_RE      # one pattern for both: a line may end with " map M dungeon|raid boss E"


def loot_feed(limit=12, hours=48, path=None):
    """The last epic (or better) items the bots brought back, most recent first."""
    path = path or LOOT_LOG
    if not os.path.exists(path):
        return None
    since = time.time() - hours * 3600
    found = []
    with open(path, "rb") as handle:
        handle.seek(0, os.SEEK_END)
        handle.seek(max(0, handle.tell() - 2 * 1024 * 1024))
        raw = handle.read().decode("utf-8", "replace")
    for line in raw.splitlines()[1:]:
        match = LOOT_RE.match(line.strip())
        if not match:
            continue
        stamp, name, cls, level, item, item_id, quality, ilvl, count = match.groups()[:9]
        when = time.mktime(time.strptime(stamp, "%Y-%m-%d %H:%M:%S"))
        if when < since or int(quality) < 3:      # rare or better: the module also notes the uncommon ones from dungeons
            continue
        found.append({"ts": round(when), "bot": name, "cls": int(cls), "level": int(level), "item": item,
                      "itemId": int(item_id), "quality": int(quality), "ilvl": int(ilvl), "count": int(count)})
    return {"hours": hours, "total": len(found), "rows": found[::-1][:limit]}


# Optional live snapshot of every online bot (bot-status.json), written every few seconds by
# mod-playerbots when AiPlayerbot.CoaStatusFile names it. Unlike the characters table it is current,
# and it carries what each bot is doing, so the map's hover cards read it. Without it the map and
# the roster fall back to the characters table, which follows the save interval.
STATUS_FILE = SETTINGS.get("botStatusFile") or os.path.join(os.path.dirname(COA_LOG), "bot-status.json")
STATUS_STALE = 60   # seconds; older than this the server has stopped writing it


def _answer(payload):
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def load_live(ctx):
    """(at, bots, bots encoded) of the realm's current snapshot, or, when there is none to show, the answer
    saying why: {"bots": [], "absent": true} on a realm with no such module (the usual case: nothing
    in the repack writes it), {"bots": [], "missing": reason} when the file is unreadable.
    The last snapshot read is kept by (mtime_ns, size), so the file is parsed once however many pages ask."""
    try:
        stat = os.stat(ctx.status_file)
    except FileNotFoundError:
        return {"bots": [], "absent": True}
    except OSError as error:
        return {"bots": [], "missing": "status file unreadable: %s" % error}
    key = (stat.st_mtime_ns, stat.st_size)
    cache = ctx.live_cache
    with ctx.live_lock:
        if cache["key"] != key:
            # The writer renames a new copy over the file; on Windows an open that lands during that
            # swap is refused, so a refused open is tried again a moment later before the card says so.
            for attempt in range(3):
                try:
                    with open(ctx.status_file, "rb") as handle:
                        data = json.loads(handle.read().decode("utf-8", errors="replace"))
                    break
                except PermissionError as error:
                    if attempt == 2:
                        return {"bots": [], "missing": "status file unreadable: %s" % error}
                    time.sleep(0.05)
                except (OSError, ValueError) as error:
                    return {"bots": [], "missing": "status file unreadable: %s" % error}
            bots = data.get("bots") or []
            cache.update(key=key, at=data.get("at") or 0, parsed=bots, bots=_answer(bots))
        return cache["at"], cache["parsed"], cache["bots"]


def live_count(ctx):
    """Bots in the realm's live snapshot, or None when there is no fresh one."""
    live = load_live(ctx)
    if isinstance(live, dict) or time.time() - float(live[0] or 0) > STATUS_STALE:
        return None
    return len(live[1])


# Creatures killed: the core keeps no achievement progress for bots (criteria 5529 stays empty), so the
# module counts each bot's killing blows since the server started ("k" in bot-status.json). That count
# starts again at every restart; kills.json keeps the running total per bot across restarts.
class KillTally:
    def __init__(self, ctx):
        self.ctx = ctx
        self.path = ctx.file("kills.json")
        self.lock = threading.Lock()
        self.saved = 0.0
        try:
            self.bots = json.load(open(self.path, encoding="utf-8")).get("bots", {})
        except (OSError, ValueError):
            self.bots = {}

    def update(self):
        """{name: kills} after reading the latest snapshot."""
        live = load_live(self.ctx)
        with self.lock:
            if not isinstance(live, dict):
                for bot in live[1]:
                    count = bot.get("k")
                    if not isinstance(count, int):
                        continue
                    last, total = self.bots.get(bot.get("n"), (0, 0))
                    # A count lower than last time is a new server run, counted from zero.
                    total += count - last if count >= last else count
                    self.bots[bot.get("n")] = (count, total)
                if time.time() - self.saved > 60:
                    write_atomic(self.path, json.dumps({"bots": self.bots}, separators=(",", ":")).encode("utf-8"))
                    self.saved = time.time()
            return {name: total for name, (_last, total) in self.bots.items()}


def live_status_body(ctx):
    """The /api/live answer, as JSON bytes: {"at", "age", "bots"} from the module's snapshot, or
    load_live()'s reason, or {"bots": [], "missing": reason} when the snapshot is stale."""
    live = load_live(ctx)
    if isinstance(live, dict):
        return _answer(live)
    at, _parsed, bots = live
    age = max(0, round(time.time() - float(at)))
    if age > STATUS_STALE:
        return _answer({"bots": [], "missing": "status file is %d s old; is the server running?" % age})
    return b'{"at": %d, "age": %d, "bots": ' % (int(at), age) + bots + b"}"


# The public page's live view: live.json beside it, every LIVE_PUBLISH_EVERY seconds. Only the
# fields the map and the cards show, and never a real player's name: a group led by a player loses
# its leader's name, and a fight with a player reads "Fighting a player".
LIVE_PUBLISH_EVERY = 12
PUBLIC_LIVE_FIELDS = ("n", "l", "hp", "pt", "pw", "m", "x", "y", "zone", "combat", "dead", "grp", "lead",
                      "task", "quests")


def real_player_names(ctx):
    """Names of the realm's characters that are not bots, read again every five minutes."""
    players = ctx.players
    if time.time() - players["at"] > 300:
        rows = mysql("SELECT c.name FROM {characters}.characters c JOIN {auth}.account a ON a.id = c.account "
                     "WHERE a.username NOT LIKE '{bots}'".format(bots=ctx.bot_like, **ctx.db))
        players.update(at=time.time(), names={row[0] for row in rows})
    return players["names"]


def public_live(bots, players):
    out = []
    for bot in bots:
        shown = {key: bot[key] for key in PUBLIC_LIVE_FIELDS if key in bot}
        if shown.get("lead") in players:
            del shown["lead"]
        task = shown.get("task") or ""
        if task.startswith("Fighting ") and task[len("Fighting "):] in players:
            shown["task"] = "Fighting a player"
        out.append(shown)
    return out


def public_live_body(ctx):
    live = load_live(ctx)
    if isinstance(live, dict):
        body = {"at": 0, "bots": [], "absent": True} if live.get("absent") else {"at": 0, "bots": []}
    else:
        at, bots, _encoded = live
        age = max(0, round(time.time() - float(at)))
        body = {"at": int(at), "age": age,
                "bots": [] if age > STATUS_STALE else public_live(bots, real_player_names(ctx))}
    return json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def live_publish_loop():
    last_error = None
    while True:
        errors = []
        for ctx in public_contexts():
            try:
                write_atomic(os.path.join(PUBLISH_DIR, ctx.public_name("live.json")), public_live_body(ctx))
            except Exception as error:  # the NAS may be asleep, a realm's database missing: the others go on
                errors.append("%s: %s" % (ctx.realm.key, error))
        if errors and "; ".join(errors) != last_error:
            print("Public live view failed:", "; ".join(errors), flush=True)
        last_error = "; ".join(errors) or None
        time.sleep(LIVE_PUBLISH_EVERY)


# Journal of the watcher (Surveiller-Et-Relancer.ps1): restarts and freezes, most recent first.
INCIDENTS_FILE = SETTINGS.get("incidentsLog")


def incidents(limit=6):
    if not INCIDENTS_FILE or not os.path.exists(INCIDENTS_FILE):
        return None
    lines = []
    for raw in open(INCIDENTS_FILE, encoding="utf-8", errors="replace"):
        line = raw.strip()
        if not line or "surveillance demarree" in line:
            continue
        lines.append(line)
    out = []
    for line in lines[-limit:][::-1]:
        when, _, what = line.partition("  ")
        out.append({"at": when.strip(), "what": what.strip()})
    return out


# Server uptime is counted from this date (on this PC: the switch to 1000 bots), else from the first start.
UPTIME_SINCE = SETTINGS.get("uptimeSince", "2000-01-01 00:00:00")
COUNT_FROM = time.mktime(time.strptime(SETTINGS["countFrom"], "%Y-%m-%d %H:%M:%S")) if SETTINGS.get("countFrom") else None

# Human, Dwarf, Night Elf, Gnome, Draenei; every other race is Horde.
ALLIANCE_RACES = {1, 3, 4, 7, 11}

HEAL = {6, 31, 37, 40, 43, 51, 98, 101}
TANK = {9, 17, 21, 22, 48, 52, 57, 60, 96, 97, 99, 100}


def repack_mysql():
    """The repack's own MySQL client, mysql/bin/mysql.exe. A wider search comes second: a repack also
    ships sources (Source/...) whose mysql.exe may not run on its own."""
    own = os.path.join(ROOT, "mysql", "bin", "mysql.exe")
    if os.path.exists(own):
        return own
    return next((p for p in glob.iglob(os.path.join(ROOT, "**", "bin", "mysql.exe"), recursive=True)
                 if os.sep + "Source" + os.sep not in p), None)


def mysql_login():
    """(mysql.exe, its login options), the same for every query."""
    if SETTINGS.get("mysqlArgs"):
        # Without "mysqlExe", look for the client inside the repack rather than at a path that only
        # exists on the machine this was written on: a server with its own bundled MySQL has no other.
        exe = SETTINGS.get("mysqlExe") or repack_mysql() or "mysql"
        login = list(SETTINGS["mysqlArgs"])
    else:
        password = json.load(open(os.path.join(ROOT, "Settings", "database.json"), encoding="utf-8"))["rootPassword"]
        exe = repack_mysql()
        if not exe:
            raise RuntimeError("no mysql.exe in %s (set mysqlExe in dashboard.json)" % ROOT)
        repack = os.path.join(ROOT, "Settings", "repack.json")
        port = json.load(open(repack, encoding="utf-8-sig")).get("mysqlPort", 3307) if os.path.exists(repack) else 3307
        # --password= even when it is empty: a bare -p would make mysql.exe wait for one on the keyboard.
        login = ["--host=127.0.0.1", "--port=%d" % port, "-uroot", "--password=" + password]
    return exe, login


def mysql(query):
    """The rows of `query`, each a list of strings. mysql.exe is asked for UTF-8 (utf8mb4): without it, it answers in
    the console's code page, and one accent (a bot's memory in French, a character's name) made the whole answer
    undecodable. errors="replace" is the net: a byte that is still not UTF-8 shows as a mark, the page still shows."""
    exe, login = mysql_login()
    charset = [] if any(o.startswith("--default-character-set") for o in login) else ["--default-character-set=utf8mb4"]
    out = subprocess.run([exe] + login + charset + ["-N", "-B", "-e", query], stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    if out.returncode:
        raise RuntimeError(mysql_error(out.stderr, out.returncode))
    return [line.split("\t") for line in (out.stdout or "").splitlines() if line]


def mysql_error(stderr, code):
    """What went wrong, without mysql.exe's warning about a password on the command line, which it prints
    first on every call and which would otherwise be all a page shows."""
    lines = [line.strip() for line in (stderr or "").splitlines() if line.strip() and "[Warning]" not in line]
    text = " ".join(lines)
    if not text or "ERROR 2002" in text or "ERROR 2003" in text or "Can't connect" in text:
        return "The database is not answering: is MySQL running? (mysql.exe exit code %d)" % code
    return text


def role_of(spec):
    if not spec:
        return "none"
    return "heal" if spec in HEAL else "tank" if spec in TANK else "dps"


def server_state(ctx):
    """Is the realm's worldserver running, its memory, and its crashes over the last day (or since countFrom).
    The monitor (webapp/monitor.py) follows each realm's own worldserver process: every realm runs the same
    worldserver.exe, so looking for that name alone no longer says which realm is up."""
    state = {"running": False, "ramMo": None, "crashes24h": 0, "lastCrash": None}
    now = MONITOR.state(ctx.realm.key)
    state["running"], state["ramMo"] = bool(now.get("running")), now.get("ramMo")
    since = (COUNT_FROM if ctx.realm.key == "coa" else None) or time.time() - 24 * 3600
    # The monitor gives each crash report to its realm (every realm's worldserver writes them in the same folder) and
    # counts the worlds that went down on their own without one; without sampling, the CoA realm reads the folder.
    crashes = (MONITOR.crashes(ctx.realm.key, since) if MONITOR.every
               else recent_crashes(ctx.realm.crashes, since) if ctx.realm.key == "coa" else [])
    state["crashes24h"] = len(crashes)
    if crashes:
        state["lastCrash"] = datetime.datetime.fromtimestamp(max(crashes)).strftime("%d/%m %H:%M")
    return state


def recent_crashes(folders, since):
    """Dates of the crash reports written after `since` in those folders."""
    return [os.path.getmtime(f) for folder in folders
            for f in glob.glob(os.path.join(glob.escape(folder), "*.txt")) if os.path.getmtime(f) > since]


def _load(path, empty):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return empty


# Names shared by every realm (the world database and the DBC files are the same): read once.
NAMES = {"specs": {}, "classes": {}, "zones": None, "xp_levels": {}}
NAMES_LOCK = threading.Lock()


def load_names():
    with NAMES_LOCK:
        if not NAMES["specs"] and os.path.exists(BUILDS):
            # The CoA specialisations by class (shipped with CoA Bots); without it the spec columns stay empty.
            for key, build in json.load(open(BUILDS, encoding="utf-8")).items():
                NAMES["specs"][key] = build["spec"]
        if not NAMES["classes"]:
            for cls, name in mysql("SELECT class, client_name FROM %s.ascension_custom_class" % DB["world"]):
                NAMES["classes"][int(cls)] = name
        if NAMES["zones"] is None:
            NAMES["zones"] = zone_names()
        if not NAMES["xp_levels"]:
            # Experience needed to reach each level, so that levels and experience compare as one number.
            total, levels = 0, {}
            for level, needed in mysql("SELECT Level, Experience FROM %s.player_xp_for_level ORDER BY Level" % DB["world"]):
                levels[int(level)] = total
                total += int(needed)
            levels[max(levels) + 1] = total
            NAMES["xp_levels"] = levels


class Stats:
    def __init__(self, ctx):
        self.ctx = ctx
        self.lock = threading.Lock()
        self.cached_at = 0.0
        self.data = None
        self.baseline = None
        self.levels_file, self.history_file = ctx.file("levels.json"), ctx.file("history.json")
        self.xp_file, self.baseline_file = ctx.file("xp-history.json"), ctx.file("baseline.json")
        self.level_ups = _load(self.levels_file, {})
        self.history = _load(self.history_file, [])
        self.xp_history = _load(self.xp_file, [])

    # The shared names, under the names the code below always used.
    specs = property(lambda self: NAMES["specs"])
    classes = property(lambda self: {**BASE_CLASSES, **NAMES["classes"]})
    zones = property(lambda self: NAMES["zones"])
    xp_levels = property(lambda self: NAMES["xp_levels"])

    def load_names(self):
        load_names()

    def get(self):
        with self.lock:
            if self.data is None or time.time() - self.cached_at > CACHE_SECONDS:
                try:
                    self.data = self.collect()
                except Exception as error:  # keep the last good data, report the problem
                    data = dict(self.data or {})
                    data["error"] = str(error)
                    self.data = data
                self.cached_at = time.time()
            return self.data

    def collect(self):
        self.load_names()
        ctx, db = self.ctx, self.ctx.db
        # The bots' average item level worn: the equipment survey's (hourly, webapp/gear.py), none before the first.
        vivant_part = getattr(ctx, "vivant", None)
        item_levels = vivant_part.gear.item_levels() if vivant_part else {}
        class_names = self.classes
        rows = mysql(
            "SELECT c.name, c.class, c.level, c.xp, c.online, TRIM(IFNULL(s.data, '0')), IFNULL(k.counter, 0), "
            "IFNULL(q.n, 0), c.totaltime, c.race, c.money, c.health, c.zone, "
            "c.map, c.position_x, c.position_y "
            "FROM {characters}.characters c JOIN {auth}.account a ON a.id = c.account "
            "LEFT JOIN {characters}.character_settings s ON s.guid = c.guid AND s.source = 'core.ascension_active_spec' "
            "LEFT JOIN {characters}.character_achievement_progress k ON k.guid = c.guid AND k.criteria = 5529 "
            "LEFT JOIN (SELECT guid, COUNT(*) n FROM {characters}.character_queststatus_rewarded GROUP BY guid) q "
            "ON q.guid = c.guid "
            "WHERE a.username LIKE '{bots}'".format(bots=ctx.bot_like, **db))
        bots = []
        counted = ctx.kills.update()
        for (name, cls, level, xp, online, spec, kills, quests, totaltime, race, money, health,
             zone, cmap, pos_x, pos_y) in rows:
            cls, spec, level, xp = int(cls), int(spec or 0), int(level), int(xp)
            bots.append({
                "name": name, "cls": class_names.get(cls, str(cls)), "level": level, "xp": xp,
                "online": online == "1", "spec": self.specs.get("%d:%d" % (cls, spec), "") if spec else "",
                "role": role_of(spec), "kills": max(int(kills), counted.get(name, 0)), "quests": int(quests), "hours": int(totaltime) / 3600.0,
                "faction": "alliance" if int(race) in ALLIANCE_RACES else "horde",
                "totalXp": self.xp_levels.get(level, 0) + xp,
                "gold": int(money) / 10000.0, "dead": int(health) == 0, "zone": int(zone),
                # Where the bot stands, for the map. These follow the character save
                # interval like every other figure here, so they lag live movement.
                "map": int(cmap), "x": float(pos_x), "y": float(pos_y),
            })

        online = [b for b in bots if b["online"]]
        totals = {
            "bots": len(bots),
            "online": len(online),
            "avgLevelOnline": round(sum(b["level"] for b in online) / len(online), 2) if online else 0,
            "maxLevel": max((b["level"] for b in bots), default=0),
            "lvl10": sum(1 for b in bots if b["level"] >= 10),
            "kills": sum(b["kills"] for b in bots),
            "quests": sum(b["quests"] for b in bots),
            "hours": round(sum(b["hours"] for b in bots)),
        }
        # Starting point of the "gains since" figures, kept on disk so restarting the dashboard does not reset it.
        # Delete baseline.json to start a new session.
        baseline_file = self.baseline_file
        if self.baseline is None and os.path.exists(baseline_file):
            self.baseline = json.load(open(baseline_file, encoding="utf-8"))
        if self.baseline is None:
            self.baseline = {"at": datetime.datetime.now().strftime("%d/%m %H:%M"), "ts": time.time(),
                             "kills": totals["kills"], "quests": totals["quests"],
                             "levels": sum(b["level"] for b in bots)}
            json.dump(self.baseline, open(baseline_file, "w", encoding="utf-8"))
        session = {
            "since": self.baseline["at"],
            "hours": round((time.time() - self.baseline["ts"]) / 3600.0, 3),
            "kills": totals["kills"] - self.baseline["kills"],
            "quests": totals["quests"] - self.baseline["quests"],
            "levels": sum(b["level"] for b in bots) - self.baseline["levels"],
        }
        count_from = COUNT_FROM if ctx.realm.key == "coa" else None
        if count_from:
            # Test run: the big figures are the gains since the baseline, not the bots' whole lives.
            totals["kills"], totals["quests"] = session["kills"], session["quests"]

        # Hours the worldserver ran since the 1000-bot setup, from AzerothCore's own uptime table. The
        # table is written every 10 minutes: the running start is counted up to now instead.
        # One table for every realm of the auth database: this realm's rows only.
        since = UPTIME_SINCE if ctx.realm.key == "coa" else "2000-01-01 00:00:00"
        starts = mysql("SELECT starttime, uptime FROM %s.uptime WHERE realmid = %d "
                       "AND starttime >= UNIX_TIMESTAMP('%s') ORDER BY starttime" % (db["auth"], ctx.realm.id, since))
        uptime_seconds = sum(int(up) for _, up in starts)
        server = server_state(ctx)
        if starts and server["running"]:
            started, recorded = int(starts[-1][0]), int(starts[-1][1])
            uptime_seconds += max(0, int(time.time()) - started - recorded)
        uptime = {"hours": round(uptime_seconds / 3600.0, 1)}
        # The tile shows this run of the worldserver; the hours added up since uptimeSince go underneath.
        if starts and server["running"]:
            uptime["runHours"] = round(max(0, int(time.time()) - int(starts[-1][0])) / 3600.0, 1)

        # Levels gained since the worldserver started, added up one level-up at a time: the sum of the
        # bots' levels also moves when level brackets send bots down, or far up, which is not play.
        server_start = int(starts[-1][0]) if starts else 0
        if self.level_ups.get("start") != server_start:
            # "total" goes on across restarts: it feeds the curves and the 24-hour comparison.
            self.level_ups = {"start": server_start, "gained": 0, "last": {}, "total": self.level_ups.get("total", 0)}
        self.level_ups.setdefault("total", self.level_ups["gained"])   # a levels.json from before the total
        last = self.level_ups["last"]
        for b in bots:
            before = last.get(b["name"])
            if before is not None and 0 < b["level"] - before <= 3:
                self.level_ups["gained"] += b["level"] - before
                self.level_ups["total"] = self.level_ups.get("total", 0) + b["level"] - before
            last[b["name"]] = b["level"]
        json.dump(self.level_ups, open(self.levels_file, "w", encoding="utf-8"))
        session["levels"] = self.level_ups["gained"]
        # Most bots already sit at the level cap: say how many, or "7 levels gained" reads as little.
        top = max((b["level"] for b in bots), default=0)
        session["atCap"], session["cap"] = sum(1 for b in bots if b.get("online") and top and b["level"] >= top), top
        session["levelHours"] = round((time.time() - server_start) / 3600.0, 3) if server_start else 0

        # Points for the curves, kept on disk so they survive a restart of the dashboard.
        now = time.time()
        if not self.history or now - self.history[-1]["ts"] >= HISTORY_EVERY:
            self.history.append({"ts": round(now), "kills": totals["kills"], "quests": totals["quests"],
                                 "levels": sum(b["level"] for b in bots), "levelUps": self.level_ups.get("total", 0),
                                 "avg": totals["avgLevelOnline"],
                                 "online": totals["online"],
                                 "dead": sum(1 for b in online if b["dead"])})
            self.history = [p for p in self.history if now - p["ts"] <= HISTORY_KEEP]
            json.dump(self.history, open(self.history_file, "w", encoding="utf-8"))

        # Experience of every bot once an hour: the gain over the last day is what the ranking uses.
        if not self.xp_history or now - self.xp_history[-1]["ts"] >= XP_EVERY:
            self.xp_history.append({"ts": round(now), "xp": {b["name"]: b["totalXp"] for b in bots}})
            self.xp_history = [p for p in self.xp_history if now - p["ts"] <= XP_KEEP]
            json.dump(self.xp_history, open(self.xp_file, "w", encoding="utf-8"))

        gains, stuck, oldest = [], None, self.xp_history[0] if self.xp_history else None
        if oldest and now - oldest["ts"] >= 600:      # under ten minutes the rate means nothing yet
            span = (now - oldest["ts"]) / 3600.0
            for b in bots:
                before = oldest["xp"].get(b["name"])
                if before is None or b["totalXp"] <= before:
                    continue
                gains.append({"name": b["name"], "cls": b["cls"], "spec": b["spec"], "role": b["role"],
                              "level": b["level"], "online": b["online"], "faction": b["faction"],
                              "xpPerHour": round((b["totalXp"] - before) / span)})
            gains.sort(key=lambda g: g["xpPerHour"], reverse=True)
            # A bot that is logged in, under the level cap and has not earned a single point of
            # experience over that whole span is stuck on something: that is what to go and look at.
            # Under an hour the figure means nothing - a bot can simply be walking to its next fight.
            if now - oldest["ts"] >= 3600:
                stuck = [b for b in bots if b["online"] and b["level"] < 60
                         and oldest["xp"].get(b["name"]) == b["totalXp"]]

        zone_counts = {}
        for b in online:
            zone_counts[b["zone"]] = zone_counts.get(b["zone"], 0) + 1

        # The last 24 hours against the 24 before them, from the same curve the page draws.
        def between(start, end, key):
            inside = [p for p in self.history if start <= p["ts"] <= end and key in p]
            return (inside[-1][key] - inside[0][key]) if len(inside) > 1 else None

        compare = {}
        # Levels from the level-up count: the sum of levels drops whenever brackets send bots back to level 1.
        for key, source in (("kills", "kills"), ("quests", "quests"), ("levels", "levelUps")):
            today = between(now - 24 * 3600, now, source)
            before = between(now - 48 * 3600, now - 24 * 3600, source)
            compare[key] = {"today": today, "before": before}

        def top(key, extra=None):
            ordered = sorted(bots, key=key, reverse=True)[:10]
            return [{k: b[k] for k in ("name", "cls", "spec", "role", "level", "xp", "kills", "quests", "online")}
                    for b in ordered]

        by_class = {}
        for b in bots:
            c = by_class.setdefault(b["cls"], {"name": b["cls"], "bots": 0, "levels": 0, "kills": 0, "best": None})
            c["bots"] += 1
            c["levels"] += b["level"]
            c["kills"] += b["kills"]
            c.setdefault("members", []).append(b)
            if c["best"] is None or (b["level"], b["xp"]) > (c["best"]["level"], c["best"]["xp"]):
                c["best"] = {"name": b["name"], "level": b["level"], "xp": b["xp"]}
        for c in by_class.values():
            # The three highest of the class, experience included so equal levels still separate.
            c["podium"] = [{"name": m["name"], "level": m["level"], "xp": m["xp"], "spec": m["spec"],
                            "role": m["role"], "online": m["online"], "faction": m["faction"]}
                           for m in sorted(c.pop("members"), key=lambda m: (m["level"], m["xp"]), reverse=True)[:3]]
        classes = sorted(({"name": c["name"], "bots": c["bots"], "avgLevel": round(c["levels"] / c["bots"], 2),
                           "kills": c["kills"], "best": c["best"], "podium": c["podium"]} for c in by_class.values()),
                         key=lambda c: c["avgLevel"], reverse=True)

        levels = {}
        for b in online:
            levels[b["level"]] = levels.get(b["level"], 0) + 1
        specs = {}
        for b in bots:
            if b["spec"]:
                k = (b["cls"], b["spec"], b["role"])
                specs[k] = specs.get(k, 0) + 1

        build = None
        if ctx.realm.key == "coa" and os.path.exists(BUILD_FILE):
            try:
                build = json.load(open(BUILD_FILE, encoding="utf-8-sig"))
            except (OSError, ValueError):
                build = None

        return {
            "build": build,
            "generatedAt": datetime.datetime.now().strftime("%H:%M:%S"),
            "generatedTs": round(time.time()),
            "realm": ctx.realm.public(),
            "server": server,
            "totals": totals,
            "session": session,
            "uptime": uptime,
            "history": self.history,
            "actions": action_usage((time.time() - count_from) / 3600.0 if count_from else 24, ctx.coa_log),
            "top": {
                "xp": top(lambda b: (b["level"], b["xp"])),
                "kills": top(lambda b: b["kills"]),
                "quests": top(lambda b: b["quests"]),
            },
            "roles": {r: sum(1 for b in online if b["role"] == r) for r in ("tank", "heal", "dps", "none")},
            "factions": {
                "online": {f: sum(1 for b in online if b["faction"] == f) for f in ("alliance", "horde")},
                "all": {f: sum(1 for b in bots if b["faction"] == f) for f in ("alliance", "horde")},
                "levelOnline": {f: round(sum(b["level"] for b in online if b["faction"] == f) /
                                         max(1, sum(1 for b in online if b["faction"] == f)), 1)
                                for f in ("alliance", "horde")},
            },
            "xpRate": {"hours": round((now - oldest["ts"]) / 3600.0, 1) if oldest else 0, "top": gains[:10]},
            "chat": chat_stats(bots={b["name"] for b in bots}, path=ctx.chat_log),
            "watch": {
                "deadNow": sum(1 for b in online if b["dead"]),
                "stuck": None if stuck is None else len(stuck),
                "stuckNames": None if stuck is None else [b["name"] for b in sorted(
                    stuck, key=lambda b: b["level"])[:8]],
                "incidents": incidents() if ctx.realm.key == "coa" else None,
            },
            "zones": [{"name": self.zones.get(zone, "Zone %d" % zone), "count": n,
                       "alliance": sum(1 for b in online if b["zone"] == zone and b["faction"] == "alliance")}
                      for zone, n in sorted(zone_counts.items(), key=lambda kv: kv[1], reverse=True)[:10]],
            "compare": compare,
            # "footer" in dashboard.json replaces the page's own line, and "" removes it: a server
            # that shares its page before it is ready may not want to point at its sources yet.
            "footer": SETTINGS.get("footer"),
            "classNames": {str(k): v for k, v in self.classes.items()},
            "bots": [{"n": b["name"], "c": b["cls"], "s": b["spec"], "r": b["role"], "l": b["level"],
                      "k": b["kills"], "q": b["quests"], "g": round(b["gold"], 1), "o": b["online"],
                      "f": b["faction"], "z": self.zones.get(b["zone"], ""), "h": round(b["hours"], 1),
                      "m": b["map"], "x": round(b["x"], 1), "y": round(b["y"], 1), "d": b["dead"],
                      "i": item_levels.get(b["name"])}
                     for b in bots],
            "loot": loot_feed(path=ctx.loot_log),
            "classes": classes,
            "levels": [{"level": lvl, "count": levels[lvl]} for lvl in sorted(levels)],
            "specs": [{"cls": c, "spec": s, "role": r, "count": n}
                      for (c, s, r), n in sorted(specs.items(), key=lambda item: item[1], reverse=True)],
        }


# The PvP page: battlegrounds, arenas and High Risk / War Mode, built by tools/pvp_build.py (shared with the
# players' site). Its file names no character; a team name is kept only for a team of random bots.
PVP_EVERY = 5 * 60


class Pvp:
    def __init__(self, ctx):
        self.ctx = ctx
        self.path = ctx.file("pvp.json")
        self.lock = threading.Lock()
        self.built = 0
        self.body = None

    def get(self):
        with self.lock:
            if self.body is None or time.time() - self.built > PVP_EVERY:
                self.body = self.build()
                self.built = time.time()
            return self.body

    def build(self):
        ctx = self.ctx
        try:
            exe, login = mysql_login()
            command = [sys.executable, "-B", os.path.join(HERE, "tools", "pvp_build.py"), "--out", self.path,
                       "--mysql", exe, "--chars-db", ctx.db["characters"], "--auth-db", ctx.db["auth"],
                       "--realm-id", str(ctx.realm.id), "--bot-prefix", ctx.realm.prefix.lower(),
                       # "Since" is a date of the server's own (a release, say): without one, the whole history.
                       "--depuis", (SETTINGS.get("pvpSince") if ctx.realm.key == "coa" else "") or "", "--plancher", ""]
            command += ["--mysql-opt=" + option for option in login]
            if SETTINGS.get("pvpSinceTitle") and ctx.realm.key == "coa":
                command += ["--depuis-titre", SETTINGS["pvpSinceTitle"]]
            conf = os.path.join(ctx.config_dir or "", "playerbots.conf")
            if ctx.config_dir and os.path.exists(conf):
                command += ["--playerbots-conf", conf]
            out = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                 encoding="utf-8", errors="replace", timeout=300,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if out.returncode:
                lines = (out.stderr or out.stdout).strip().splitlines()
                raise RuntimeError(lines[-1] if lines else "pvp_build.py: code %d" % out.returncode)
            return open(self.path, "rb").read()
        except Exception as error:
            return json.dumps({"error": str(error)}).encode("utf-8")


# ---------------------------------------------------------------- realms
# Classes of the original game: the world database names only CoA's own classes (12 and up). Class 10 is the
# Wildcard realm's Hero.
BASE_CLASSES = {1: "Warrior", 2: "Paladin", 3: "Hunter", 4: "Rogue", 5: "Priest", 6: "Death Knight", 7: "Shaman",
                8: "Mage", 9: "Warlock", 10: "Hero", 11: "Druid"}


def _repack_settings():
    try:
        return json.load(open(os.path.join(ROOT, "Settings", "repack.json"), encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def coa_realm():
    """The CoA realm as dashboard.json (or the repack) describes it: the dashboard of every version before 2.8."""
    repack = _repack_settings()
    crashes = [SETTINGS["crashesDir"]] if SETTINGS.get("crashesDir") else [os.path.join(ROOT, "Core", "Crashes"),
                                                                          os.path.join(ROOT, "CoA-Bots", "Core", "Crashes")]
    prefix = realms.conf_value(os.path.join(CONFIG_DIR or "", "playerbots.conf"), "AiPlayerbot.RandomBotAccountPrefix")
    world_port = 0 if SETTINGS.get("worldserverPath") else int(SETTINGS.get("worldPort") or repack.get("worldPort") or 0)
    return realms.Realm("coa", SETTINGS.get("realmId") or 1, SETTINGS.get("realmName") or "Conquest of Azeroth", DB,
                        logs=os.path.dirname(COA_LOG), config_dir=CONFIG_DIR, crashes=crashes, files=HERE,
                        prefix=prefix or "rndbot", world_port=world_port,
                        ra_port=int(SETTINGS.get("raPort") or repack.get("raPort") or 0),
                        pid_file=None if SETTINGS.get("worldserverPath") else os.path.join(ROOT, ".state", "world.json"),
                        here=HERE)


class Context:
    """One realm and everything the dashboard keeps for it: its journals, its live snapshot, its figures."""

    def __init__(self, realm):
        self.realm = realm
        self.db = realm.db
        self.bot_like = realm.bot_like
        coa = realm.key == "coa"
        logs = realm.logs
        self.coa_log = COA_LOG if coa else os.path.join(logs, "CoaBots.log")
        self.chat_log = CHAT_LOG if coa else os.path.join(logs, "Chat.log")
        self.loot_log = LOOT_LOG if coa else os.path.join(logs, "BotLoot.log")
        self.status_file = STATUS_FILE if coa else os.path.join(logs, "bot-status.json")
        self.config_dir = realm.config_dir
        self.live_cache = {"key": None, "at": 0, "parsed": [], "bots": b"[]"}
        self.live_lock = threading.Lock()
        self.players = {"at": 0.0, "names": set()}
        self.kills = KillTally(self)
        self.stats = Stats(self)
        self.pvp = Pvp(self)
        self.market = market.Market(mysql, self)
        # Made-up figures only on a test realm ("vivantDemo": true in dashboard.json); players see what to turn on.
        self.vivant = vivant.Vivant(self, mysql, SETTINGS.get("squidbotDir"), demo=bool(SETTINGS.get("vivantDemo")),
                                    dbc_dir=DBC_DIR, gear_every=int(SETTINGS.get("gearEvery", 3600) or 0))
        self._armory = None
        self.armory_error = None

    def file(self, name):
        return self.realm.file(name)

    def public_name(self, name):
        """stats.json for the CoA realm (as before), stats-wildcard.json for the others."""
        if self.realm.key == "coa":
            return name
        stem, dot, ext = name.rpartition(".")
        return "%s-%s.%s" % (stem, self.realm.key, ext)

    @property
    def armory(self):
        if self._armory is None and self.armory_error is None:
            try:
                from webapp.armory import Armory
                self._armory = Armory(mysql, self.db, _armory_names, DBC_DIR, os.path.join(HERE, "icons"), guess_client(),
                                      web_icons=SETTINGS.get("webIcons", True) is not False, bot_accounts=self.bot_like,
                                      gold=self.vivant.gear.gold_of)
            except Exception as error:  # noqa: BLE001  the dashboard runs without its armory
                self.armory_error = "%s: %s" % (type(error).__name__, error)
        return self._armory


REALMS = realms.discover(ROOT, SETTINGS, HERE, coa_realm())
CONTEXTS = []          # filled below, once every class they use is defined
BY_KEY = {}


def context(key):
    return BY_KEY.get(key) or CONTEXTS[0]


MONITOR = monitor.Monitor(REALMS, ROOT, lambda key: live_count(context(key)),
                          every=int(SETTINGS.get("monitorEvery", 60)), coa_exe=SETTINGS.get("worldserverPath"),
                          use_ra=SETTINGS.get("console", True) is not False,
                          live=lambda key: context(key).vivant.live_figures(),
                          refresh=lambda: refresh_realms())
GM = gm.Gm(ROOT, mysql, os.path.join(HERE, "data", "gm-actions.jsonl"))
# The server's settings belong to the launcher, which builds every .conf file again at each start: the dashboard
# only reads them, unless dashboard.json asks for its own Settings page (a server run without the launcher).
CONFIG_EDIT = SETTINGS.get("settingsPage") is True
GM_ENABLED = SETTINGS.get("gmTools", True) is not False and SETTINGS.get("console", True) is not False


SUMMARY_EVERY = 60


def summary(ctx):
    """A realm's counts in one light query, kept a minute: what the realms page shows for every realm at once
    (the full figures of a realm are only worked out for the realm being looked at)."""
    cached = getattr(ctx, "_summary", None)
    if cached and time.time() - cached[0] < SUMMARY_EVERY:
        return cached[1]
    db, bots = ctx.db, ctx.bot_like
    is_bot = "a.username LIKE '%s'" % bots
    player = "(a.username NOT LIKE '%s' AND a.username NOT LIKE 'AHBOT%%')" % bots
    try:
        row = mysql(
            "SELECT SUM({b}), SUM({b} AND c.online), ROUND(AVG(IF({b} AND c.online, c.level, NULL)), 1), "
            "MAX(IF({b}, c.level, NULL)), SUM({p}), SUM({p} AND c.online), "
            "SUM({b} AND c.online AND c.race IN (1, 3, 4, 7, 11)), SUM({b} AND c.online AND c.health = 0) "
            "FROM {c}.characters c JOIN {a}.account a ON a.id = c.account".format(
                b=is_bot, p=player, c=db["characters"], a=db["auth"]))[0]
        n = lambda v: int(float(v)) if v not in (None, "", "NULL") else 0  # noqa: E731
        out = {"bots": n(row[0]), "botsOnline": n(row[1]), "avgLevel": float(row[2]) if row[2] not in ("", "NULL") else None,
               "maxLevel": n(row[3]), "players": n(row[4]), "playersOnline": n(row[5]),
               "alliance": n(row[6]), "horde": n(row[1]) - n(row[6]), "dead": n(row[7])}
    except Exception as error:  # noqa: BLE001
        out = {"error": (str(error).splitlines() or [""])[0][:200]}
    ctx._summary = (time.time(), out)
    return out


NO_CONFIG = ("The server's settings are changed in the launcher (Management tab): it writes them again at every start. "
             "\"settingsPage\": true in dashboard.json brings this page back for a server run without the launcher.")


def pvp_setup(ctx):
    """What decides whether this realm's bots play battlegrounds and arenas, and whether the games are kept, read
    from the files its last start used (the launcher writes them; the PvP page only says what to change there)."""
    modules = ctx.config_dir or ""
    world = os.path.join(os.path.dirname(os.path.normpath(modules)), "worldserver.conf")
    bots = os.path.join(modules, "playerbots.conf")
    return {"joinBG": realms.conf_value(bots, "AiPlayerbot.RandomBotJoinBG"),
            "autoJoinBG": realms.conf_value(bots, "AiPlayerbot.RandomBotAutoJoinBG"),
            "storeStatistics": realms.conf_value(world, "Battleground.StoreStatistics.Enable")}


REALMS_LOCK = threading.Lock()
REALMS_LOOKED = [time.time()]


def refresh_realms(every=10):
    """Add the realms the launcher created since the dashboard started (Royaumes/<key>), without a restart."""
    if SETTINGS.get("realms") is False or realms.bound(SETTINGS):
        return
    with REALMS_LOCK:
        if time.time() - REALMS_LOOKED[0] < every:
            return
        REALMS_LOOKED[0] = time.time()
        for realm in realms.discover(ROOT, SETTINGS, HERE, REALMS[0])[1:]:
            if realm.key in BY_KEY:
                continue
            ctx = Context(realm)
            MONITOR.add_realm(realm)       # its track first: the monitor's round may already see it in REALMS
            BY_KEY[realm.key] = ctx
            CONTEXTS.append(ctx)
            REALMS.append(realm)
            print("New realm: %s (%s)" % (realm.name, realm.key), flush=True)


STATIC_REF = re.compile(r'(href|src)="static/([\w.-]+\.(?:js|css))"')


def versioned_page():
    """index.html with ?v=<the file's hash> on its scripts and style sheet, as the public copy does: a browser that
    kept the old files (a proxy, a cache before no-store) takes the new ones after an update, no forced reload."""
    page = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()

    def stamp(match):
        try:
            body = open(os.path.join(HERE, "static", match.group(2)), "rb").read()
        except OSError:
            return match.group(0)
        return '%s="static/%s?v=%s"' % (match.group(1), match.group(2), hashlib.sha1(body).hexdigest()[:10])
    return STATIC_REF.sub(stamp, page).encode("utf-8")


_REALMLIST_READ = set()


def realmlist_name(ctx):
    """The CoA realm's name from the auth database's realmlist (the name players see in the realm list), when
    dashboard.json gives none: a player with one realm sets nothing. Read once; tried again while MySQL is down."""
    realm = ctx.realm
    if realm.key != "coa" or SETTINGS.get("realmName") or realm.key in _REALMLIST_READ:
        return
    try:
        rows = mysql("SELECT name FROM %s.realmlist WHERE id = %d" % (ctx.db["auth"], int(realm.id)))
    except Exception:  # noqa: BLE001  MySQL not up yet: the default name until the next question
        return
    _REALMLIST_READ.add(realm.key)
    if rows and rows[0] and rows[0][0].strip():
        realm.name = rows[0][0].strip()


def realms_overview():
    """GET /api/realms: every realm, its state now, and its figures when they were already read."""
    refresh_realms()
    out = []
    for ctx in CONTEXTS:
        realmlist_name(ctx)
        state = MONITOR.state(ctx.realm.key)
        points = MONITOR.series(ctx.realm.key).get("points", [])
        out.append(dict(ctx.realm.public(), state=state, worldPort=ctx.realm.world_port, counts=summary(ctx),
                        crashes=server_state(ctx)["crashes24h"],
                        spark=[{"ts": p["ts"], "bots": p.get("bots"), "tick": p.get("tick"), "ram": p.get("ram")}
                               for p in points[-180:]]))
    return {"realms": out, "monitorEvery": MONITOR.every, "gm": GM_ENABLED, "settingsPage": CONFIG_EDIT}


def public_contexts():
    """The realms the public copy and the local network page show: turned on, and listed in publicRealms."""
    return [ctx for ctx in CONTEXTS if not ctx.realm.disabled and (not PUBLIC_REALMS or ctx.realm.key in PUBLIC_REALMS)]


def public_realms():
    """realms.json of the public copy: names and whether each is up, nothing else."""
    out = []
    for ctx in public_contexts():
        state = MONITOR.state(ctx.realm.key)
        out.append(dict(ctx.realm.public(), running=bool(state.get("running")), bots=state.get("bots"),
                        players=state.get("players")))
    return {"realms": out}


def write_atomic(path, body):
    # Visitors never read a half-written file: write aside, then swap.
    temporary = path + ".tmp"
    with open(temporary, "wb") as handle:
        handle.write(body)
    os.replace(temporary, path)


# What a public copy (publishDir) may carry, key by key. A key added to the stats
# later stays on this machine until it is listed here: the public copy is chosen, not filtered.
PUBLIC_KEYS = ("realm", "build", "generatedAt", "generatedTs", "totals", "session", "uptime", "history", "actions",
               "top", "roles", "factions", "xpRate", "zones", "compare", "footer", "classNames", "bots",
               "loot", "classes", "levels", "specs")


def vivant_payload(ctx):
    """Living world's figures of a realm, its zones named (the modules give zone ids: AreaTable.dbc names them)."""
    payload = ctx.vivant.get()
    places = [z for topic, key in (("world", "zones"), ("monde", "invasions"), ("monde", "rushes"))
              if topic not in payload["demo"] for z in (payload.get(topic) or {}).get(key) or [] if isinstance(z, dict) and z.get("zone")]
    if "world" not in payload["demo"] and isinstance((payload.get("world") or {}).get("everyone"), dict):
        places += [z for z in payload["world"]["everyone"].get("zones") or [] if isinstance(z, dict) and z.get("zone")]
    if places:
        names = _armory_names()[2]
        for zone in places:
            if not zone.get("name"):
                zone["name"] = names.get(zone.get("zone"), "")
    return payload


# Living world in the public copy: read only, and never the live log (raw lines), the events journal (free text),
# an error text (paths, SQL), made-up demo figures, or a name that may be a real player's (the buyer of a craft
# order, a group's leader, who did a server first or a guild order, the players of a Dungeon Clear run).
PUBLIC_VIVANT_DROP = ("log", "events")
PUBLIC_VIVANT_NAMES = ("buyer", "leader", "by")


def public_vivant(payload):
    data = json.loads(json.dumps(payload))
    for key in PUBLIC_VIVANT_DROP:
        data.pop(key, None)
    for topic in data.get("demo") or []:
        data[topic] = None
        data.setdefault("missing", []).append(topic)
    data["demo"] = []
    # Enchanters: the bots only, a real player's name never reaches the public page.
    enchanters = data.get("enchanters")
    if isinstance(enchanters, dict):
        for key in ("horde", "alliance", "feed", "feedBlue"):
            enchanters[key] = [{k: v for k, v in row.items() if k != "bot"} for row in enchanters.get(key) or [] if row.get("bot")]

    def clean(node):
        if isinstance(node, dict):
            for key in list(node):
                if key in ("error", "module") or key in PUBLIC_VIVANT_NAMES \
                        or (key == "players" and isinstance(node[key], list)):
                    del node[key]
                else:
                    clean(node[key])
        elif isinstance(node, list):
            for item in node:
                clean(item)
    clean(data)
    return data


def public_copy(data):
    """Stats for the public page. Never: real players' chat, memory, crashes, the watch journal,
    paths, configuration or error text."""
    public = {key: data[key] for key in PUBLIC_KEYS if key in data}
    public["server"] = {"running": bool((data.get("server") or {}).get("running"))}
    watch = data.get("watch") or {}
    public["watch"] = {key: watch.get(key) for key in ("deadNow", "stuck", "stuckNames")}
    # Only what bots said, counted: no line of text, and no real player's name.
    public["chat"] = (data.get("chat") or {}).get("bots")
    # The bots online only: the map and the roster show nothing else, and the offline ones were two
    # thirds of the file. A name of an offline bot in a ranking is then shown, not linked.
    public["bots"] = [bot for bot in data.get("bots") or [] if bot.get("o")]
    return public


# Code between these markers only works against the local server (settings, map extraction, the live chat
# feed, live status). The public copy is built without it, so it is absent there, not just hidden.
PRIVATE_JS = re.compile(r"/\* private:start \*/.*?/\* private:end \*/", re.S)
PRIVATE_HTML = re.compile(r"<!-- private:start -->.*?<!-- private:end -->", re.S)
# Nothing of the kind may survive into a public file; publishing stops if one does.
PRIVATE_LEFT = re.compile(r"/api/|private:(?:start|end)|server\.js|minds\.js|legends\.js|alts\.js|"
                          r"id=\"(?:settings|feedCard|artPrompt|artPanel|serverPage|marketPage|gmPage|mindsPage)\"")
# The server pages' script is private; Living world (public since 24/11, read only) needs only its first helpers:
# the words (SW), ago, coins, the quality colours and getJson, which end where the server's health begins.
SERVER_HELPERS = re.compile(r"(const SERVER_WORDS = .*?)/\* -+ server health", re.S)


def public_files():
    """{relative path: bytes} of the public page, checked for private leftovers."""
    def read(*parts):
        return open(os.path.join(HERE, *parts), "rb").read()

    script = PRIVATE_JS.sub("", read("static", "dashboard.js").decode("utf-8"))
    script = script.replace('const API = "/api/stats";', 'const API = "stats.json";', 1)                    .replace('const PVP_API = "/api/pvp";', 'const PVP_API = "pvp.json";', 1)                    .replace("const PUBLIC = false;", "const PUBLIC = true;", 1)                    .replace('const REALMS_API = "/api/realms";', 'const REALMS_API = "realms.json";', 1)
    style = read("static", "dashboard.css")
    helpers = SERVER_HELPERS.search(read("static", "server.js").decode("utf-8"))
    if not helpers:
        raise RuntimeError("the helpers of server.js were not found for the public vivant.js")
    living = "/* Helpers of the server pages, for Living world. */\n" + helpers.group(1) + "\n" \
        + PRIVATE_JS.sub("", read("static", "vivant.js").decode("utf-8"))
    page = PRIVATE_HTML.sub("", read("index.html").decode("utf-8"))
    # A visitor's browser keeps the old script and style otherwise: name each by its content.
    for name, body in (("dashboard.js", script.encode("utf-8")), ("dashboard.css", style), ("vivant.js", living.encode("utf-8"))):
        page = page.replace('"static/%s"' % name,
                            '"static/%s?v=%s"' % (name, hashlib.sha1(body).hexdigest()[:10]), 1)
    for name, text in (("index.html", page), ("dashboard.js", script), ("vivant.js", living)):
        left = PRIVATE_LEFT.search(text)
        if left:
            raise RuntimeError("private code left in the public %s: %r" % (name, left.group(0)))
    if "const PUBLIC = true;" not in script:
        raise RuntimeError("the public dashboard.js is not switched to its public mode")

    files = {"index.html": page.encode("utf-8"), "static/dashboard.js": script.encode("utf-8"),
             "static/dashboard.css": style, "static/vivant.js": living.encode("utf-8")}
    if os.path.exists(os.path.join(HERE, "worldmap.json")):
        files["worldmap.json"] = read("worldmap.json")          # zone outlines only, no game art
    fonts = os.path.join(HERE, "static", "fonts")
    for name in os.listdir(fonts):
        files["static/fonts/" + name] = read("static", "fonts", name)
    return files


def publish_static():
    """Copy the public page to PUBLISH_DIR, unchanged files left alone."""
    for relative, body in public_files().items():
        target = os.path.join(PUBLISH_DIR, *relative.split("/"))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        try:
            if open(target, "rb").read() == body:
                continue
        except OSError:
            pass
        write_atomic(target, body)


MAP_FILE = re.compile(r"^(?:[0-9]+|zones/[A-Za-z0-9]+)\.png$")


def map_files():
    """The maps the page can show: one per continent of worldmap.json and one per zone in it."""
    try:
        world = json.load(open(os.path.join(HERE, "worldmap.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    names = {"%s.png" % key for key in world.get("continents", {})}
    names |= {"zones/%s.png" % z["name"] for c in world.get("continents", {}).values() for z in c.get("zones", [])}
    names |= {"zones/%s.png" % z["name"] for z in world.get("offworld", [])}
    return names


def publish_maps():
    """Copy the maps the page shows (extracted from the client into maps/) beside the public page.
    About 70 MB: a file is copied only when it is new or its size or date changed, never re-read."""
    source = os.path.join(HERE, "maps")
    if not os.path.isdir(source):
        return
    wanted = map_files()
    for folder, _dirs, names in os.walk(source):
        for name in names:
            path = os.path.join(folder, name)
            relative = os.path.relpath(path, source).replace(os.sep, "/")
            if not MAP_FILE.match(relative) or relative not in wanted:
                continue
            target = os.path.join(PUBLISH_DIR, "maps", *relative.split("/"))
            here = os.stat(path)
            try:
                there = os.stat(target)
                if there.st_size == here.st_size and int(there.st_mtime) == int(here.st_mtime):
                    continue
            except OSError:
                pass
            os.makedirs(os.path.dirname(target), exist_ok=True)
            write_atomic(target, open(path, "rb").read())
            os.utime(target, (here.st_atime, here.st_mtime))


# The gear curves keep one point a day even when nobody opens the page: every SURVEY_CHECK s, each running realm
# without a survey this hour wakes its modules and surveys (Vivant.unattended). A visitor or the public copy makes it a no-op.
SURVEY_CHECK = 300
SURVEY_STOP = threading.Event()


def survey_loop():
    while not SURVEY_STOP.wait(SURVEY_CHECK):
        for ctx in CONTEXTS:
            if ctx.realm.disabled or SURVEY_STOP.is_set():
                continue
            try:
                ctx.vivant.unattended(lambda key=ctx.realm.key: bool(MONITOR.state(key).get("running")), SURVEY_STOP)
            except Exception as error:  # noqa: BLE001  one realm's trouble never stops the others
                print("Unattended survey of %s failed:" % ctx.realm.key, error, flush=True)


def publish_loop():
    while True:
        try:
            os.makedirs(PUBLISH_DIR, exist_ok=True)
            publish_static()
            publish_maps()
            write_atomic(os.path.join(PUBLISH_DIR, "realms.json"),
                         json.dumps(public_realms(), ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
            for ctx in public_contexts():
                try:
                    write_atomic(os.path.join(PUBLISH_DIR, ctx.public_name("stats.json")),
                                 json.dumps(public_copy(ctx.stats.get()), ensure_ascii=False,
                                            separators=(",", ":")).encode("utf-8"))
                    write_atomic(os.path.join(PUBLISH_DIR, ctx.public_name("vivant.json")),
                                 json.dumps(public_vivant(vivant_payload(ctx)), ensure_ascii=False,
                                            separators=(",", ":")).encode("utf-8"))
                    pvp = ctx.pvp.get()
                    if b'"error"' not in pvp[:20]:
                        write_atomic(os.path.join(PUBLISH_DIR, ctx.public_name("pvp.json")), pvp)
                except Exception as error:  # one realm's trouble never keeps the others from publishing
                    print("Public copy of %s failed:" % ctx.realm.key, error, flush=True)
        except Exception as error:  # the NAS may be asleep or unreachable: retry next minute
            print("Public copy failed:", error, flush=True)
        time.sleep(PUBLISH_EVERY)


def config_payload(ctx):
    """Current bot settings of the realm, plus whether its server is up.

    This never touches the database, so the settings panel works with the server
    stopped, which is when it is most useful. A realm of the launcher shows the values its last start used,
    with the ones changed for it since (Royaumes\\<key>\\settings.json) on top: the launcher builds its files
    again from those at every start.
    """
    settings = botconfig.read_settings(ctx.config_dir)
    notes = []
    launcher = ctx.realm.key != "coa"
    if launcher:
        own = realms.own_settings(ROOT, ctx.realm.key)
        for setting in settings:
            changed = (own.get(setting["file"]) or {}).get(setting["key"])
            if changed is not None:
                setting["value"] = changed.strip('"') if setting["kind"] == "quoted" else changed
                setting["present"] = True
            setting["locked"] = setting["key"] in realms.IMPOSED
        notes.append("These are the settings of the %s realm. The launcher writes its files again at every start, "
                     "from the CoA realm's settings and the ones changed here; the greyed ones belong to the "
                     "realm's game mode." % ctx.realm.name)
    # Say so when the LLM chat module's config is not there, rather than leaving a
    # gap the user has to guess at.
    if any(not s["present"] for s in settings if s["file"] == botconfig.BOTMINDS):
        notes.append("LLM chat settings appear once mod-bot-minds is installed "
                     "and its mod_bot_minds.conf is in the modules folder.")
    return {
        "realm": ctx.realm.public(),
        "settings": settings,
        "warnings": botconfig.override_warnings(settings),
        "overrides": botconfig.OVERRIDES,
        "recipes": botconfig.RECIPES,
        "configDir": ctx.config_dir,
        "serverRunning": server_state(ctx).get("running", False),
        "notes": notes,
    }


def apply_realm_settings(ctx, changes):
    """Settings of a realm of the launcher: into its settings.json (what the next start uses), and into its current
    files so the page shows them at once. Returns (written, backups, errors) like botconfig.apply_settings."""
    errors = {key: problem for key, value in changes.items() for problem in [botconfig.validate(key, value)] if problem}
    errors.update({key: "set by the realm's game mode" for key in changes if key in realms.IMPOSED})
    if errors:
        return {}, [], errors
    by_file = {}
    for key, value in changes.items():
        entry = botconfig.BY_KEY[key]
        text = str(value).strip()
        by_file.setdefault(entry.file, {})[key] = '"%s"' % text if entry.kind == "quoted" else text
    realms.write_own_settings(ROOT, ctx.realm.key, by_file)
    return botconfig.apply_settings(ctx.config_dir, changes, os.path.join(CONFIG_BACKUPS, ctx.realm.key))


# The maps: tools/gen_art.py reads the player's own client and writes maps/ (maps only,
# no interface art).
# The page's button runs it here, in a child process with this same Python, so nothing
# needs installing. One run at a time; its progress is kept for GET /api/art.
ART_TOOL = os.path.join(HERE, "tools", "gen_art.py")
ART_LOCK = threading.Lock()
ART_JOB = {"running": False, "step": 0, "total": 0, "label": "", "log": [], "error": None,
           "finished": None, "client": None}


def guess_client():
    """A game client folder near the repack: one holding Data/common.MPQ. `gameClient` in
    dashboard.json wins; otherwise the repack's own folder, its children and its
    siblings are looked at, which covers the usual repack-beside-client layout."""
    if SETTINGS.get("gameClient"):
        return SETTINGS["gameClient"]
    if not ROOT:
        return None
    parent = os.path.dirname(os.path.abspath(ROOT))
    places = [ROOT]
    for folder in (ROOT, parent):
        try:
            places += [os.path.join(folder, name) for name in sorted(os.listdir(folder))]
        except OSError:
            pass
    for place in places:
        if os.path.isfile(os.path.join(place, "Data", "common.MPQ")):
            return place
    return None


def art_status():
    """What maps are on disk, the current or last run, and a client folder to suggest."""
    maps = glob.glob(os.path.join(HERE, "maps", "*.png")) + glob.glob(os.path.join(HERE, "maps", "zones", "*.png"))
    with ART_LOCK:
        job = dict(ART_JOB, log=ART_JOB["log"][-12:])
    return {
        "maps": len(maps),
        "job": job,
        "suggestedClient": guess_client(),
        "dbcDir": DBC_DIR,
    }


def run_art(client):
    """Run tools/gen_art.py to the end, keeping ART_JOB current. Runs on its own thread."""
    command = [sys.executable, "-B", ART_TOOL, "--client", client, "--dbc", DBC_DIR, "--root", HERE]
    try:
        child = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, encoding="utf-8", errors="replace",
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for line in child.stdout:
            line = line.rstrip()
            with ART_LOCK:
                match = re.match(r"^STEP (\d+)/(\d+) (.*)$", line)
                if match:
                    ART_JOB["step"], ART_JOB["total"] = int(match.group(1)), int(match.group(2))
                    ART_JOB["label"] = match.group(3)
                else:
                    ART_JOB["log"].append(line)
                    if line.startswith("ERROR "):
                        ART_JOB["error"] = line[len("ERROR "):]
        code = child.wait()
        with ART_LOCK:
            if code and not ART_JOB["error"]:
                ART_JOB["error"] = (ART_JOB["log"] or ["the tool stopped with code %d" % code])[-1]
    except OSError as error:
        with ART_LOCK:
            ART_JOB["error"] = "could not start the tool: %s" % error
    with ART_LOCK:
        ART_JOB["running"] = False
        ART_JOB["finished"] = time.time()


def start_art(client):
    """Start a run; returns None, or why it cannot start."""
    client = (client or "").strip().strip('"')
    if not client:
        return "Give the game client folder."
    if not os.path.isfile(os.path.join(client, "Data", "common.MPQ")):
        return "No Data\\common.MPQ in %s: pick the folder the game itself is installed in." % client
    if not DBC_DIR or not os.path.isfile(os.path.join(DBC_DIR, "ChrClasses.dbc")):
        return "The server's dbc folder was not found; set dbcDir in dashboard.json."
    with ART_LOCK:
        if ART_JOB["running"]:
            return "Already running."
        ART_JOB.update({"running": True, "step": 0, "total": 0, "label": "Starting", "log": [],
                        "error": None, "finished": None, "client": client})
    threading.Thread(target=run_art, args=(client,), daemon=True).start()
    return None


def _armory_names():
    try:
        load_names()
    except Exception:  # noqa: BLE001  database down, or no coa-level-builds.json: what can be read still is
        # Zones first: they come from AreaTable.dbc, not from the database that may be the reason we are here.
        try:
            if NAMES["zones"] is None:
                NAMES["zones"] = zone_names()
        except Exception:  # noqa: BLE001  zone names fall back to numbers
            pass
        try:
            if not NAMES["classes"]:
                for cls, name in mysql("SELECT class, client_name FROM %s.ascension_custom_class" % DB["world"]):
                    NAMES["classes"][int(cls)] = name
        except Exception:  # noqa: BLE001  names fall back to numbers, the sheet still answers
            pass
    return {**BASE_CLASSES, **NAMES["classes"]}, NAMES["specs"], NAMES["zones"] or {}


# The armory (webapp/): character sheets on the dashboard itself (and in the CoA Server Manager, which shows this
# page), never in the public copy. It reads the same databases with the same mysql client; the DBC names and the
# icons (local client, else wow.zamimg.com unless "webIcons" is false) are optional extras.
def minds_payload(ctx, player="", offset=0):
    """GET /api/minds: CoA Mind's settings, its state file, and a page of the bots' memory (read only)."""
    out = dict(minds.read_settings(ctx.config_dir), realm=ctx.realm.key, console=GM_ENABLED,
               running=bool(MONITOR.state(ctx.realm.key).get("running")), launcher=ctx.realm.key != "coa")
    try:
        out["status"] = minds.status(ctx.vivant.mind())
    except Exception:  # noqa: BLE001  no state file: an empty state
        out["status"] = None
    days = next((row["value"] for row in out["settings"] if row["key"] == "AiPlayerbot.CoaMind.MemoryDays"), 30)
    db = dict(ctx.db, playerbots=ctx.db.get("playerbots") or DB.get("playerbots") or "acore_playerbots")
    try:
        out["memory"] = minds.memory(mysql, db, time.time(), days, player, offset)
    except Exception as error:  # noqa: BLE001  CoA Bots before 3.4: no memory table yet (ERROR 1146); else the error
        text = (str(error).splitlines() or [""])[0][:160]
        out["memory"] = {"rows": [], "more": False, "missing": "1146" in text, "error": text}
    return out


def legends_store(ctx):
    """IA Legends of a realm: the module's table in its playerbots database (shipped and player's rows, by state)."""
    return legends.Legends(mysql, dict(ctx.db, playerbots=ctx.db.get("playerbots") or DB.get("playerbots") or "acore_playerbots"))


def alts_store(ctx):
    """The alts' personality (CoA Bots 3.5): the player's characters and the module's alt_rp table."""
    return altrp.AltRp(mysql, dict(ctx.db, playerbots=ctx.db.get("playerbots") or DB.get("playerbots") or "acore_playerbots"),
                       ctx.bot_like)


def minds_write(ctx, changes):
    """The Minds page's settings. The CoA realm: its playerbots.conf, in place (the launcher edits it in place too and never
    writes it again at a start). A launcher realm: its settings.json, which the launcher applies at every start (any key,
    added when the file lacks it), and its current playerbots.conf so the page and a .coamind reload see it at once."""
    written, backup, errors = minds.write_settings(ctx.config_dir, changes, os.path.join(CONFIG_BACKUPS, ctx.realm.key))
    if errors or ctx.realm.key == "coa":
        return written, backup, errors
    realms.write_own_settings(ROOT, ctx.realm.key,
                              {minds.PLAYERBOTS: {key: minds.checked(key, value)[0] for key, value in written.items()}})
    return written, backup, errors


from webapp.armory import BadRequest as ArmoryBadRequest, NotFound as ArmoryNotFound  # noqa: E402


def armory_answer(ctx, path, query):
    """(status, payload) for /api/armory, /api/armory/status and /api/armory/character."""
    armory = ctx.armory
    if armory is None:
        return 503, {"error": "The armory could not start: %s" % ctx.armory_error}
    name = (query.get("name") or [""])[0][:40]
    try:
        if path == "/api/armory/status":
            return 200, armory.status()
        if path == "/api/armory/character":
            return 200, armory.sheet(name)
        return 200, armory.search(name)
    except ArmoryBadRequest as error:
        return 400, {"error": str(error)}
    except ArmoryNotFound as error:
        return 404, {"error": str(error)}
    except Exception as error:  # noqa: BLE001  database down or refusing: say so, keep running
        text = (str(error).splitlines() or [""])[0][:200]
        return 503, {"error": text if text.startswith("The database") else "The game database did not answer: " + text}


def answer_or_error(work):
    """(status, payload) of `work()`, or the database's trouble as a 503 the page can show."""
    try:
        return 200, work()
    except gm.GmError as error:
        return 400, {"error": str(error)}
    except Exception as error:  # noqa: BLE001
        text = (str(error).splitlines() or [""])[0][:200]
        return 503, {"error": text}


class Handler(http.server.BaseHTTPRequestHandler):
    def _send(self, body, content_type, status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload, status=200):
        self._send(json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8", status)

    # The server binds to 127.0.0.1, but a web page open in the same browser can still reach it:
    # a foreign site can POST a form to localhost (CSRF), or point its own name at 127.0.0.1 and
    # read the answers (DNS rebinding). So every request must name this server in Host, and a
    # write must also come from this page (Origin) with a JSON body, which no form can send.
    def _allowed_hosts(self):
        return {"%s:%d" % (name, PORT) for name in ("127.0.0.1", "localhost", "[::1]")}

    def _own_host(self):
        if (self.headers.get("Host") or "").lower() in self._allowed_hosts():
            return True
        self._json({"error": "unknown host"}, 403)
        return False

    def _local_only(self):
        origin = (self.headers.get("Origin") or "").lower()
        content_type = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if self.client_address[0] not in ("127.0.0.1", "::1"):
            self._json({"error": "writes are allowed from this machine only"}, 403)
            return False
        if origin and origin not in {"http://" + host for host in self._allowed_hosts()}:
            self._json({"error": "writes are allowed from this dashboard's own page only"}, 403)
            return False
        if content_type != "application/json":
            self._json({"error": "expected Content-Type: application/json"}, 415)
            return False
        return True

    def _realm(self):
        """The realm a request is about: ?realm=<key>, the CoA realm without one."""
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        return context((query.get("realm") or ["coa"])[0])

    def _minds(self, ctx, action, body):
        """The Minds page's buttons: test the address, write the settings, and two console lines (reload, forget)."""
        if action == "test":
            self._json(minds.test(body.get("url")))
            return
        if action == "settings":
            written, backup, errors = minds_write(ctx, body.get("changes"))
            self._json({"errors": errors} if errors else {"written": written, "backup": os.path.basename(backup) if backup else None},
                       400 if errors else 200)
            return
        if action not in ("reload", "forget"):
            self._json({"error": "unknown action"}, 404)
            return
        if not GM_ENABLED:
            self._json({"error": "The world console is turned off in dashboard.json (gmTools, console)."}, 403)
            return
        try:
            line = ".coamind reload" if action == "reload" else minds.forget_line(body.get("player"), body.get("bot"))
        except ValueError as error:
            self._json({"error": str(error)}, 400)
            return
        try:
            answer = ra.command(ROOT, MONITOR._ra_port(ctx.realm), line, timeout=8)
        except ra.RaError as error:
            self._json({"error": str(error)}, 502)
            return
        self._json({"line": line, "answer": (answer or "").strip()[:500]})

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > 65536:
            raise ValueError("too long")
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
        if not isinstance(body, dict):
            raise ValueError("not an object")
        return body

    def _icon(self, leaf):
        """icons/<name>.png: an item icon for the armory, taken from the game client the first time."""
        armory = CONTEXTS[0].armory
        body = armory.icons.png(leaf[:-4]) if armory and leaf.endswith(".png") else None
        if body is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Cache-Control", "public, max-age=604800")     # an icon never changes
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self._own_host():
            return
        path = self.path.split("?")[0]
        ctx = self._realm()
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        first = lambda key: (query.get(key) or [None])[0]  # noqa: E731
        if path == "/api/stats":
            self._json(ctx.stats.get())
        elif path == "/api/realms":
            self._json(realms_overview())
        elif path == "/api/perf":
            ctx.vivant.watch_world()
            self._json(dict(MONITOR.series(ctx.realm.key, "week" if first("span") == "week" else "day"),
                            realm=ctx.realm.public(), crashes=server_state(ctx), cores=procinfo.cores()))
        elif path == "/api/market":
            self._json(ctx.market.get())
        elif path == "/api/vivant":
            self._json(vivant_payload(ctx))
        elif path == "/api/gm":
            if not GM_ENABLED:
                self._json({"error": "The GM tools are turned off in dashboard.json (gmTools)."}, 403)
                return
            running = bool(MONITOR.state(ctx.realm.key).get("running"))
            status, payload = answer_or_error(lambda: GM.overview(ctx, MONITOR._ra_port(ctx.realm), running))
            zones = _armory_names()[2] if status == 200 else {}
            for player in payload.get("players") or []:
                player["zoneName"] = zones.get(player["zone"], "")
            self._json(payload, status)
        elif path == "/api/legends":
            status, payload = answer_or_error(lambda: legends_store(ctx).payload())
            self._json(payload, status)
        elif path == "/api/alts":
            status, payload = answer_or_error(lambda: alts_store(ctx).payload())
            self._json(payload, status)
        elif path == "/api/minds":
            status, payload = answer_or_error(lambda: minds_payload(ctx, first("player") or "", int(first("offset") or 0)))
            self._json(payload, status)
        elif path == "/api/config":
            if not CONFIG_EDIT:
                self._json({"error": NO_CONFIG}, 403)
                return
            self._json(config_payload(ctx))
        elif path == "/api/logs":
            # A launcher realm takes its journals from the CoA realm's worldserver.conf at every start.
            self._json(dict(botconfig.log_setup(CONTEXTS[0].config_dir), serverRunning=server_state(ctx).get("running", False)))
        elif path == "/api/pvp":
            self._send(ctx.pvp.get(), "application/json; charset=utf-8")
        elif path == "/api/pvpsetup":
            self._json(pvp_setup(ctx))
        elif path == "/api/art":
            self._json(art_status())
        elif path == "/api/live":
            self._send(live_status_body(ctx), "application/json; charset=utf-8")
        elif path == "/api/chat":
            self._json(chat_feed(first("limit") or 100, first("kind"), first("q"), first("bot"), path=ctx.chat_log))
        elif path in ("/api/armory", "/api/armory/status", "/api/armory/character"):
            status, payload = armory_answer(ctx, path, query)
            self._json(payload, status)
        elif path.startswith("/icons/"):
            self._icon(path[len("/icons/"):])
        elif path == "/worldmap.json":
            target = os.path.join(HERE, "worldmap.json")
            if not os.path.exists(target):
                self._json({"error": "worldmap.json has not been generated"}, 404)
                return
            self._send(open(target, "rb").read(), "application/json; charset=utf-8")
        elif path.startswith("/maps/"):
            # The stitched continent and zone maps, extracted from the client by
            # tools/gen_mapart.py. Only "<id>.png" and "zones/<Folder>.png" are served.
            leaf = path[len("/maps/"):]
            if not re.match(r"^(?:[0-9]+|zones/[A-Za-z0-9]+)\.png$", leaf):
                self.send_error(404)
                return
            target = os.path.join(HERE, "maps", *leaf.split("/"))
            if not os.path.exists(target):
                self.send_error(404)
                return
            body = open(target, "rb").read()
            stamp = time.strftime("%a, %d %b %Y %H:%M:%S GMT",
                                  time.gmtime(os.path.getmtime(target)))
            if self.headers.get("If-Modified-Since") == stamp:
                self.send_response(304)
                self.send_header("Last-Modified", stamp)
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            # Revalidate rather than cache hard: regenerating the art must show up
            # immediately, and a 304 costs nothing.
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Last-Modified", stamp)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path.startswith("/static/"):
            leaf = path[len("/static/"):]
            kind = STATIC_TYPES.get(os.path.splitext(leaf)[1])
            if not kind or not re.match(r"^(?:fonts/)?[a-z0-9-]+\.(?:css|js|woff2)$", leaf):
                self.send_error(404)
                return
            target = os.path.join(HERE, "static", *leaf.split("/"))
            if not os.path.exists(target):
                self.send_error(404)
                return
            self._send(open(target, "rb").read(), kind)
        elif path in ("/", "/index.html"):
            self._send(versioned_page(), "text/html; charset=utf-8")
        else:
            self.send_error(404)

    def do_POST(self):
        if not self._own_host():
            return
        path = self.path.split("?")[0]
        ctx = self._realm()
        if path == "/api/pvpsetup":
            # Keeping the battlegrounds played is for this dashboard alone: nothing else sets it, and the launcher does
            # not manage it. Written where every realm's next start takes it from (the CoA realm's template and file).
            if not self._local_only():
                return
            try:
                changed, _backup = botconfig.enable_logs(CONTEXTS[0].config_dir, CONFIG_BACKUPS, botconfig.BG_STATISTICS)
            except Exception as error:           # noqa: BLE001
                self._json({"error": "%s: %s" % (type(error).__name__, error)}, 500)
                return
            self._json(dict(pvp_setup(ctx), changed=changed))
            return
        if path == "/api/gm":
            if not self._local_only():
                return
            if not GM_ENABLED:
                self._json({"error": "The GM tools are turned off in dashboard.json (gmTools)."}, 403)
                return
            try:
                body = self._body()
            except ValueError:
                self._json({"error": "expected a JSON object"}, 400)
                return
            status, payload = answer_or_error(lambda: GM.run(ctx, MONITOR._ra_port(ctx.realm), body))
            self._json(payload, status)
            return
        if path.startswith("/api/legends/"):
            if not self._local_only():
                return
            try:
                body = self._body()
            except ValueError:
                self._json({"error": "expected a JSON object"}, 400)
                return
            payload, errors = legends_store(ctx).change(path[len("/api/legends/"):], body)
            self._json({"errors": errors} if errors else payload, 400 if errors else 200)
            return
        if path.startswith("/api/alts/"):
            if not self._local_only():
                return
            try:
                body = self._body()
            except ValueError:
                self._json({"error": "expected a JSON object"}, 400)
                return
            payload, errors = alts_store(ctx).change(path[len("/api/alts/"):], body)
            self._json({"errors": errors} if errors else payload, 400 if errors else 200)
            return
        if path.startswith("/api/minds/"):
            if not self._local_only():
                return
            try:
                body = self._body()
            except ValueError:
                self._json({"error": "expected a JSON object"}, 400)
                return
            self._minds(ctx, path[len("/api/minds/"):], body)
            return
        if path == "/api/art":
            if not self._local_only():
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
            except ValueError:
                self._json({"error": "expected a JSON object"}, 400)
                return
            problem = start_art(body.get("client") if isinstance(body, dict) else None)
            if problem:
                self._json({"error": problem}, 400)
                return
            self._json(art_status())
            return
        if path in ("/api/logs", "/api/config") and not CONFIG_EDIT:
            self._json({"error": NO_CONFIG}, 403)
            return
        if path == "/api/logs":
            if not self._local_only():
                return
            # A launcher realm's worldserver.conf is written again at every start from the CoA realm's: the journals
            # are turned on there, and every realm has them from its next start.
            ctx = CONTEXTS[0]
            try:
                changed, backup = botconfig.enable_logs(ctx.config_dir, CONFIG_BACKUPS)
            except Exception as error:           # noqa: BLE001
                self._json({"error": "%s: %s" % (type(error).__name__, error)}, 500)
                return
            self._json(dict(botconfig.log_setup(ctx.config_dir), changed=changed,
                            backup=os.path.basename(backup) if backup else None,
                            serverRunning=server_state(ctx).get("running", False)))
            return
        if path != "/api/config":
            self.send_error(404)
            return
        if not self._local_only():
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            changes = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
            if not isinstance(changes, dict) or not changes:
                self._json({"error": "expected a JSON object of settings"}, 400)
                return
            if ctx.realm.key == "coa":
                written, backups, errors = botconfig.apply_settings(ctx.config_dir, changes, CONFIG_BACKUPS)
            else:
                written, backups, errors = apply_realm_settings(ctx, changes)
            if errors:
                self._json({"errors": errors}, 400)
                return
            running = server_state(ctx).get("running", False)
            self._json({
                "written": written,
                "backups": [os.path.basename(b) for b in backups],
                "serverRunning": running,
                # Read at startup, so a stopped server needs nothing further.
                "note": ("The server is running, so settings marked restart will not take "
                         "effect until it is restarted."
                         if running else
                         "The server is stopped, so these take effect the next time it starts."),
                "settings": config_payload(ctx)["settings"],
            })
        except Exception as error:               # noqa: BLE001 - report, never 500 blindly
            self._json({"error": "%s: %s" % (type(error).__name__, error)}, 500)

    def log_message(self, *args):
        pass


_LAN_FILES = {"key": None, "files": {}}


def lan_files():
    """public_files(), built again only when one of its sources changes."""
    sources = [os.path.join(HERE, *name) for name in (("index.html",), ("static", "dashboard.js"),
                                                     ("static", "dashboard.css"), ("worldmap.json",))]
    key = tuple(os.path.getmtime(path) if os.path.exists(path) else 0 for path in sources)
    if key != _LAN_FILES["key"]:
        _LAN_FILES.update(key=key, files=public_files())
    return _LAN_FILES["files"]


class LanHandler(Handler):
    """The public page for the other machines of the local network: the same files and the same
    filtered stats as the public copy (publishDir), and nothing else. Nothing can be written here."""
    def do_GET(self):
        path = urllib.parse.urlsplit(self.path).path
        leaf = path.lstrip("/") or "index.html"
        realm = re.match(r"^(stats|live|pvp|vivant)(?:-([a-z]{3,12}))?\.json$", leaf)
        ctx = BY_KEY.get(realm.group(2) or "coa") if realm else None
        if realm and (ctx is None or ctx not in public_contexts()):
            self.send_error(404)
            return
        try:
            if leaf == "realms.json":
                self._send(json.dumps(public_realms(), ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
                           "application/json; charset=utf-8")
            elif realm and realm.group(1) == "stats":
                self._send(json.dumps(public_copy(ctx.stats.get()), ensure_ascii=False, separators=(",", ":"))
                           .encode("utf-8"), "application/json; charset=utf-8")
            elif realm and realm.group(1) == "vivant":
                self._send(json.dumps(public_vivant(vivant_payload(ctx)), ensure_ascii=False, separators=(",", ":"))
                           .encode("utf-8"), "application/json; charset=utf-8")
            elif realm and realm.group(1) == "live":
                self._send(public_live_body(ctx), "application/json; charset=utf-8")
            elif realm and realm.group(1) == "pvp":
                body = ctx.pvp.get()
                # The error text may hold paths: visitors only learn that the figures are missing.
                self._send(b'{"error":"unavailable"}' if b'"error"' in body[:20] else body,
                           "application/json; charset=utf-8")
            elif leaf.startswith("maps/"):
                name = leaf[len("maps/"):]
                target = os.path.join(HERE, "maps", *name.split("/"))
                if MAP_FILE.match(name) and name in map_files() and os.path.exists(target):
                    self._send(open(target, "rb").read(), "image/png")
                else:
                    self.send_error(404)
            elif leaf in lan_files():
                kind = {".html": "text/html; charset=utf-8", ".json": "application/json; charset=utf-8"}
                self._send(lan_files()[leaf], kind.get(os.path.splitext(leaf)[1])
                           or STATIC_TYPES.get(os.path.splitext(leaf)[1], "application/octet-stream"))
            else:
                self.send_error(404)
        except Exception as error:               # noqa: BLE001
            print("Local network page failed:", error, flush=True)
            self.send_error(500)

    def do_POST(self):
        self.send_error(405)


for _realm in REALMS:
    CONTEXTS.append(Context(_realm))
    BY_KEY[_realm.key] = CONTEXTS[-1]
# The realms the public copy and the local network page show: all of them unless dashboard.json lists some.
PUBLIC_REALMS = set(SETTINGS.get("publicRealms") or ())     # empty: every realm, those created later too


if __name__ == "__main__":
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print("SquidBots dashboard: http://localhost:%d  (Ctrl+C to stop)" % PORT, flush=True)
    if len(REALMS) > 1:
        print("Realms: %s" % ", ".join("%s (%s)" % (r.name, r.key) for r in REALMS), flush=True)
    MONITOR.start()
    threading.Thread(target=survey_loop, daemon=True).start()
    if PUBLISH_DIR:
        threading.Thread(target=publish_loop, daemon=True).start()
        threading.Thread(target=live_publish_loop, daemon=True).start()
        print("Public copy refreshed every minute in %s (live view every %d s)" % (PUBLISH_DIR, LIVE_PUBLISH_EVERY),
              flush=True)
    if LAN_PORT:
        try:
            lan = http.server.ThreadingHTTPServer((LAN_LISTEN, LAN_PORT), LanHandler)
            threading.Thread(target=lan.serve_forever, daemon=True).start()
            print("Public page on the local network: http://<this PC's address>:%d (read-only)" % LAN_PORT, flush=True)
        except OSError as error:                 # port taken or refused: the dashboard itself still runs
            print("Local network page not started on %s:%d: %s" % (LAN_LISTEN, LAN_PORT, error), flush=True)
    try:
        server.serve_forever()
    finally:
        SURVEY_STOP.set()

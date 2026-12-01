"""The Minds page: CoA Mind (CoA Bots 3.4), the bots that answer players with a language model the player runs himself.

The dashboard only connects and configures: the player installs Ollama and his models; the page tests the address,
lists the models Ollama has, writes the module's settings (AiPlayerbot.CoaMind.*, playerbots.conf), shows the module's
state file and the bots' memory of each player, and erases a memory through the world console. It never writes the
database. Contract: D:/CoA-Commun/tmp/COAMIND-DASHBOARD-CONTRAT.md (CoA IA MIND, module coamind-34).
"""
import datetime
import json
import os
import re
import shutil
import time
import urllib.error
import urllib.request

PLAYERBOTS = "playerbots.conf"
TABLE = "playerbots_coa_mind_memory"
PAGE = 50                   # memory rows per page, newest first
STALE = 30                  # mind.json older than this (s) is not shown: the module writes every 10 s while watched
TEST_TIMEOUT = 4.0          # the "Test" button: Ollama on the same network answers /api/tags at once

# key, kind, default, lowest, highest, label, help. Out of bounds, the module takes the nearest bound: the page does
# the same before writing, so the file says what the world uses.
KEYS = [
    ("AiPlayerbot.CoaMind.Enable", "bool", "0", None, None, "CoA Mind on",
     "Bots answer the players who talk to them with your language model. Off: they keep their usual lines."),
    ("AiPlayerbot.CoaMind.Url", "url", "http://127.0.0.1:11434", None, None, "Ollama address",
     "Where your Ollama listens, http only (the module does not speak https). The default is this machine."),
    ("AiPlayerbot.CoaMind.Model", "model", "gemma3n:e4b", None, None, "Model",
     "One of the models your Ollama has (Test lists them); \"name\" finds \"name:latest\". Empty: nothing is called."),
    ("AiPlayerbot.CoaMind.KeepAliveMinutes", "int", "10", 1, 60, "Free the graphics card after (minutes without a talk)",
     "The model stays in video memory this long after the last line, then Ollama gives the card back to the game. "
     "The first line after that reloads it, and a usual line answers that one."),
    ("AiPlayerbot.CoaMind.TimeoutMs", "int", "6000", 1000, 30000, "Longest wait for an answer (ms)",
     "Past this, the bot answers with one of its usual lines instead."),
    ("AiPlayerbot.CoaMind.Workers", "int", "1", 1, 4, "Answers written at once",
     "More answers at once need a stronger machine for Ollama."),
    ("AiPlayerbot.CoaMind.QueueMax", "int", "8", 1, 64, "Questions waiting at most",
     "A question past this is answered with a usual line."),
    ("AiPlayerbot.CoaMind.MaxTurns", "int", "12", 1, 100, "Exchanges kept in a talk",
     "How much of the current talk the model is given."),
    ("AiPlayerbot.CoaMind.EndMinutes", "int", "10", 1, 60, "A talk ends after (minutes of silence)", ""),
    ("AiPlayerbot.CoaMind.MemoryDays", "int", "30", 1, 90, "Memory kept (days)",
     "What a bot remembers of a player is forgotten after this many days without meeting."),
    ("AiPlayerbot.CoaMind.Temperature", "float", "0.8", 0, 2, "Temperature",
     "Low: steady answers. High: more varied ones."),
    ("AiPlayerbot.CoaMind.NumPredict", "int", "80", 16, 512, "Longest answer (tokens)", ""),
    ("AiPlayerbot.CoaMind.NumCtx", "int", "4096", 1024, 32768, "Model context (tokens)",
     "More context needs more memory on the Ollama machine."),
    ("AiPlayerbot.CoaMind.LogConversations", "bool", "0", None, None, "Show the conversations here",
     "The players' words and the bots' answers, on this private page only. Off by default."),    # CoA Bots 3.5 (coamind-35 playerbots.conf.dist; CoaLiveConfig.cpp clamps RaidRepliesMax to 1-3, Min to 1-Max)
    ("AiPlayerbot.CoaMind.Guild", "bool", "1", None, None, "My guild's bots answer me in /g",
     "The bots of your guild answer your guild chat; they know your rank."),
    ("AiPlayerbot.CoaMind.IncludeAlts", "bool", "1", None, None, "My alts talk with IA MIND+",
     "Your own alts in your group talk with IA MIND+ like the realm's bots (0: commands only, as before)."),
    ("AiPlayerbot.CoaMind.AltPersonality", "bool", "1", None, None, "My alts have a personality",
     "Your alts get an RP side: a mood, and your own words for them (200 characters), edited here."),
    ("AiPlayerbot.CoaMind.RaidRepliesMax", "int", "3", 1, 3, "Bots answering a line to the whole raid, at most",
     "Most bots that answer one raid or battleground line to everyone (1: one bot, as before)."),
    ("AiPlayerbot.CoaMind.RaidRepliesMin", "int", "2", 1, 3, "Bots answering a line to the whole raid, surely",
     "Bots that surely answer a raid line to everyone, from 10 members (within RaidRepliesMax)."),
    # AltChatter (CoA IA MIND 6179749a): the server raises Max to Min when it is lower
    ("AiPlayerbot.CoaMind.AltChatter", "bool", "1", None, None, "My alts chat in party now and then",
     "In a party (not a raid) with your own alts, now and then ONE alt says a short line of its own in party chat, in its "
     "character (AltPersonality), in your language: the zone, its level, what the group does. Never in a fight, never "
     "within a minute of your own line, never twice in a row the same alt; with the model cold or busy, the turn is "
     "skipped (no bank line). Needs AiPlayerbot.CoaMind.IncludeAlts = 1 and AltPersonality = 1."),
    ("AiPlayerbot.CoaMind.AltChatterMinMinutes", "int", "5", 1, 60, "Alts' chatter: shortest wait (minutes)",
     "The wait between two of these lines in one party, drawn each time between Min and Max minutes."),
    ("AiPlayerbot.CoaMind.AltChatterMaxMinutes", "int", "10", 1, 120, "Alts' chatter: longest wait (minutes)",
     "The wait between two of these lines in one party, drawn each time between Min and Max minutes."),
]
BY_KEY = {row[0]: row for row in KEYS}
# (Min, Max, the one the module moves) pairs: Min never above Max. RaidReplies: Min goes down to Max (CoaLiveConfig.cpp);
# AltChatter: Max goes up to Min (CoA IA MIND, 01/12).
MIN_MAX = [("AiPlayerbot.CoaMind.RaidRepliesMin", "AiPlayerbot.CoaMind.RaidRepliesMax", "min"),
           ("AiPlayerbot.CoaMind.AltChatterMinMinutes", "AiPlayerbot.CoaMind.AltChatterMaxMinutes", "max")]
URL = re.compile(r"^http://([A-Za-z0-9.-]+|\[[0-9A-Fa-f:.]+\])(:\d{1,5})?$")
LOCAL_HOSTS = ("127.0.0.1", "localhost", "[::1]")
NAME = re.compile(r"^[^\W\d_]{2,12}$")       # a character's name: letters only (accents too)


def clean_url(value):
    """(url, None) for http://host[:port] with the ending / taken off, or (None, why). The module refuses https and
    user:pass@ (CoaMindHttp.h ParseUrl): a test that passes on https would leave the world with CoA Mind turned off."""
    text = str(value or "").strip().rstrip("/")
    if text.lower().startswith("https://"):
        return None, "https is not supported by CoA Mind: use http://"
    if "@" in text:
        return None, "no user or password in the address"
    match = URL.match(text)
    if not match:
        return None, "expected http://host or http://host:port, without a path"
    if match.group(2) and not 0 < int(match.group(2)[1:]) < 65536:
        return None, "the port must be between 1 and 65535"
    return text, None


def is_local(url):
    host = (URL.match(url or "") or [None, ""])[1] or ""
    return host.lower() in LOCAL_HOSTS


def test(value, opener=urllib.request.urlopen, timeout=TEST_TIMEOUT):
    """The "Test" button, from the dashboard's server (no browser CORS): GET <url>/api/tags, the models' names only."""
    url, problem = clean_url(value)
    if problem:
        return {"ok": False, "error": problem}
    started = time.time()
    try:
        with opener(url + "/api/tags", timeout=timeout) as answer:
            data = json.loads(answer.read(1 << 20).decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError) as error:
        reason = getattr(error, "reason", None) or error
        return {"ok": False, "url": url, "error": "no answer from Ollama at this address (%s)" % str(reason)[:120]}
    names = [m.get("name") for m in (data.get("models") or []) if isinstance(m, dict) and m.get("name")] \
        if isinstance(data, dict) else []
    return {"ok": True, "url": url, "local": is_local(url), "models": sorted(set(names)),
            "ms": int((time.time() - started) * 1000)}


def _line(key):
    return re.compile(r"^([ \t]*%s[ \t]*=[ \t]*)([^\r\n]*?)([ \t]*)(?=\r?$)" % re.escape(key), re.M)


def _unquote(text):
    text = (text or "").strip()
    return text[1:-1] if len(text) >= 2 and text[0] == text[-1] == '"' else text


def read_settings(conf_dir):
    """Every CoaMind key with its value in playerbots.conf, or its default when the file does not have it yet."""
    try:
        text = open(os.path.join(conf_dir or "", PLAYERBOTS), encoding="utf-8-sig", errors="replace").read()
    except OSError:
        text = None
    out = []
    for key, kind, default, low, high, label, help_text in KEYS:
        match = _line(key).search(text) if text is not None else None
        out.append({"key": key, "kind": kind, "default": default, "min": low, "max": high, "label": label,
                    "help": help_text, "value": _unquote(match.group(2)) if match else default, "present": bool(match)})
    return {"file": text is not None, "settings": out}


def checked(key, value):
    """(text the .conf gets, None) or (None, why). Numbers out of bounds are taken to the nearest bound."""
    row = BY_KEY.get(key)
    if not row:
        return None, "unknown setting"
    kind, low, high = row[1], row[3], row[4]
    text = str(value if value is not None else "").strip()
    if "\n" in text or "\r" in text or '"' in text:
        return None, "one line, without quotes"
    if kind == "bool":
        return (text, None) if text in ("0", "1") else (None, "expected 0 or 1")
    if kind == "url":
        url, problem = clean_url(text)
        return ('"%s"' % url, None) if url else (None, problem)
    if kind == "model":
        return ('"%s"' % text, None) if len(text) <= 100 and re.match(r"^[\w.:/@+-]*$", text) else (None, "not a model name")
    try:
        number = float(text) if kind == "float" else int(text)
    except ValueError:
        return None, "expected a number"
    number = min(max(number, low), high)
    return (("%g" % number) if kind == "float" else str(int(number))), None


def write_settings(conf_dir, changes, backup_dir):
    """Write `changes` ({key: value}) into playerbots.conf: in place, or in a "CoA Mind" block at the end for the keys the
    file does not have yet. A backup first; nothing written when one value is refused. Returns (written, backup, errors)."""
    errors, values = {}, {}
    for key, value in (changes or {}).items():
        text, problem = checked(key, value)
        if problem:
            errors[key] = problem
        else:
            values[key] = text
    for low, high, moved in MIN_MAX:   # what the module does with Min above Max, the file says too
        if not errors and (low in values or high in values):
            now = {row["key"]: row["value"] for row in read_settings(conf_dir)["settings"]}
            top = int(values.get(high, now.get(high) or BY_KEY[high][2]))
            bottom = int(values.get(low, now.get(low) or BY_KEY[low][2]))
            if bottom > top:
                values.update({low: str(top)} if moved == "min" else {high: str(bottom)})
    if errors or not values:
        return {}, None, errors or {"": "nothing to write"}
    path = os.path.join(conf_dir or "", PLAYERBOTS)
    try:
        with open(path, encoding="utf-8", errors="replace", newline="") as handle:
            text = handle.read()
    except OSError:
        return {}, None, {PLAYERBOTS: "file not found: %s" % path}
    updated, added = text, []
    for key, value in values.items():
        pattern = _line(key)
        if pattern.search(updated):
            updated = pattern.sub(lambda m: m.group(1) + value + m.group(3), updated, count=1)
        else:
            added.append("%s = %s" % (key, value))
    if added:
        newline = "\r\n" if "\r\n" in updated else "\n"
        block = ["", "###################################################################################################",
                 "# CoA Mind (CoA Bots 3.4): written by the SquidBots dashboard, Minds page", ""] + added + [""]
        updated = updated.rstrip("\r\n") + newline + newline.join(block)
    if updated == text:
        return {key: _unquote(value) for key, value in values.items()}, None, {}
    os.makedirs(backup_dir, exist_ok=True)
    backup = os.path.join(backup_dir, "%s.%s.bak" % (PLAYERBOTS, datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")))
    shutil.copy2(path, backup)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(updated)
    return {key: _unquote(value) for key, value in values.items()}, backup, {}


def status(state, now=None):
    """mind.json as the page shows it, or None when there is none or it is older than STALE s (the module writes it
    every 10 s while the page is open and CoA Mind is on)."""
    now = time.time() if now is None else now
    if not isinstance(state, dict) or not state.get("at") or now - float(state["at"]) > STALE:
        return None
    keep = ("at", "enable", "url", "model", "reachable", "models", "pingMs", "lastError", "p50", "p95", "queued",
            "refused", "answers", "fallback", "forgets", "talks", "memories", "memoryDays", "log")
    out = {key: state[key] for key in keep if key in state}
    if "fallback" in out:
        out["fallback"], out["filters"] = fallback(out["fallback"])
    return out


def _counts(value):
    """{name: count} with the numbers only: a key that is not a count (an object, a text) is left out."""
    if not isinstance(value, dict):
        return {}
    return {str(k): int(v) for k, v in value.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}


def fallback(value):
    """mind.json's "fallback": the counts by cause (timeout, http, filter, queue and any later one) and, since module
    ad25f706, "filters": the filter's count by word list ({"interdit": 1}). (counts, filters), numbers only."""
    return _counts(value), _counts(value.get("filters") if isinstance(value, dict) else None)


def memory(query, db, now, days, player="", offset=0):
    """What the bots remember of the players, newest first, PAGE rows (+1 to know there is more). Read only."""
    days = min(max(int(days or 30), 1), 90)
    where = "m.last >= %d" % (int(now) - days * 86400)
    name = typed_name(player)
    if name:
        if not NAME.match(name):
            return {"rows": [], "more": False, "error": "a character's name is letters only"}
        where += " AND p.name = '%s'" % name.replace("'", "")
    rows = query(
        "SELECT m.bot, b.name, m.player, p.name, m.met, m.last, m.summary, m.facts, m.events "
        "FROM {pb}.{table} m LEFT JOIN {c}.characters b ON b.guid = m.bot LEFT JOIN {c}.characters p ON p.guid = m.player "
        "WHERE {where} ORDER BY m.last DESC LIMIT {limit} OFFSET {offset}".format(
            pb=db["playerbots"], table=TABLE, c=db["characters"], where=where, limit=PAGE + 1, offset=max(int(offset or 0), 0)))
    out = []
    for row in rows[:PAGE]:
        bot, bot_name, guid, player_name, met, last, summary, facts = row[:8]
        out.append({"bot": bot_name or "#%s" % bot, "player": player_name or "#%s" % guid, "met": int(met or 0),
                    "last": int(last or 0), "summary": summary or "", "facts": _list(facts, 5),
                    "events": [_event(e) for e in _list(row[8] if len(row) > 8 else None, 10)]})
    return {"rows": out, "more": len(rows) > PAGE, "days": days}


def typed_name(text):
    """The character's name in what was typed: its first word, so that a name shown with a nickname ("Aldo Rex", as
    in the conversations' journal) finds the character "Aldo"."""
    words = str(text or "").split()
    return words[0] if words else ""


def _list(text, most):
    """A JSON list of strings from the memory table, or [] when it is not one."""
    try:
        items = json.loads(text or "[]")
    except ValueError:
        return []
    return [str(item) for item in items][:most] if isinstance(items, list) else []


def _event(text):
    """ "dungeon:Deadmines" -> {"kind": "dungeon", "detail": "Deadmines"}: kinds dungeon, rez, duel_won, duel_lost, order."""
    kind, _, detail = text.partition(":")
    return {"kind": kind.strip(), "detail": detail.strip()}


def forget_line(player, bot=""):
    """The console line of the Erase button, or ValueError: names are letters only, so nothing else reaches the console."""
    player, bot = str(player or "").strip(), str(bot or "").strip()
    if not NAME.match(player) or (bot and not NAME.match(bot)):
        raise ValueError("a character's name is letters only")
    return ".coamind forget %s%s" % (player, " " + bot if bot else "")

"""IA Legends (CoA Bots 3.4.1): the legends the CoA Mind bots know, praised when a player names one.

The module's table, acore_playerbots.playerbots_coa_mind_legends (format fixed by CoA IA MIND, 30/11):
  slug VARCHAR(48) PK | name VARCHAR(32) | aliases VARCHAR(160) joined by "|" | topo VARCHAR(300)
  | state ENUM('shipped','edited','deleted') | shipped_name / shipped_aliases / shipped_topo NULL | updated_at INT
An update always rewrites shipped_*, and name/aliases/topo only where state is still 'shipped': what the player
edited or deleted is never undone. A deleted row is never DELETEd, it stays as a tombstone. The module reads the
rows whose state is not 'deleted' every 60 s: nothing to reload.
The page's states: shipped; edited (a shipped legend the player changed); yours (state 'edited', no shipped_*: the
player added it); deleted (a shipped one, listed so it can be restored; the player's own deleted ones are hidden).
It is player text that ends up in a prompt and in HTML: clean() keeps it on one line, bounded, without the
characters the module strips ({}[]<>"`\\ and the control characters), so the player sees what will be kept; the
page escapes it, and every value goes into SQL as a hex literal (armory.sql_value).
"""
import re
import time
import unicodedata

from webapp.armory import sql_value

TABLE = "playerbots_coa_mind_legends"
NAME_MAX, ALIAS_MAX, ALIASES_MAX, TEXT_MAX = 24, 24, 5, 300
LISTED_MAX = 200    # the module reads at most 200 rows that are not deleted (sorted by slug)
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,47}$")
STRIPPED = set('{}[]<>"`\\|')     # the module's list, and "|" which joins the aliases


def _line(value, limit):
    """One line of text: no control characters (newlines included) nor the stripped ones, spaces folded."""
    text = "".join(" " if unicodedata.category(c).startswith("C") else "" if c in STRIPPED else c for c in str(value or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text, len(text) > limit


# The module's reply filter (CoA IA MIND, 01/12: CoaMind::Banned, legends_sql.py). A word is a run of [a-z0-9] or of
# non-ASCII letters; a banned word must be the whole word: "bot", "BOTS", "robot" are refused, "bothered" and
# "SquidBots" pass. Sentences are cut after . ! or ?; past 110 characters (code points) one is flagged. A warning
# only: the text is saved, the module drops it (legend) or ignores it (alt). static/legends.js repeats the rule.
BOT_WORD = re.compile(r"(?<![A-Za-z0-9\u0080-\U0010ffff])(?:ro)?bots?(?![A-Za-z0-9\u0080-\U0010ffff])", re.I)
SENTENCE_MAX = 110
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def warnings(text):
    """The filter's reasons to refuse this text: ["bot"] and/or ["sentence"], or []."""
    text = str(text or "")
    found = ["bot"] if BOT_WORD.search(text) else []
    if any(len(s) > SENTENCE_MAX for s in SENTENCE_END.split(text)):
        found.append("sentence")
    return found


def clean(entry):
    """(legend, errors): name, aliases and text bounded and on one line. errors: field -> message (English)."""
    entry = entry if isinstance(entry, dict) else {}
    errors = {}
    name, long_name = _line(entry.get("name"), NAME_MAX)
    if not name:
        errors["name"] = "A name is needed."
    elif long_name:
        errors["name"] = "At most %d characters." % NAME_MAX
    raw = entry.get("aliases") or []
    if isinstance(raw, str):
        raw = raw.split(",")
    aliases, seen = [], {name.lower()}
    for alias in raw if isinstance(raw, list) else []:
        alias, too_long = _line(alias, ALIAS_MAX)
        if too_long:
            errors["aliases"] = "At most %d characters each." % ALIAS_MAX
        # "=Name" counts only as written, case too (the module's rule): such aliases differ by their case
        same = alias if alias.startswith("=") else alias.lower()
        if alias and alias != "=" and same not in seen:
            seen.add(same)
            aliases.append(alias)
    if len(aliases) > ALIASES_MAX:
        errors["aliases"] = "At most %d aliases." % ALIASES_MAX
    text, long_text = _line(entry.get("text"), TEXT_MAX)
    if not text:
        errors["text"] = "A few sentences are needed."
    elif long_text:
        errors["text"] = "At most %d characters." % TEXT_MAX
    return {"name": name, "aliases": aliases, "text": text}, errors


def _null(value):
    return None if value in (None, "NULL") else value


def _aliases(value):
    return [a for a in (value or "").split("|") if a]


def row_of(fields):
    """A table row (mysql -B: strings, NULL as "NULL") as the page shows it, or None when it is not listed."""
    slug, name, aliases, topo, state, s_name, s_aliases, s_topo, at = (list(fields) + [None] * 9)[:9]
    s_name = _null(s_name)
    if not SLUG_RE.match(slug or "") or state not in ("shipped", "edited", "deleted"):
        return None
    if state == "deleted" and s_name is None:
        return None                                  # the player's own legend, deleted: nothing to restore
    row = {"key": slug, "name": name or "", "aliases": _aliases(aliases), "text": topo or "", "at": int(at or 0)}
    if s_name is not None:
        row["shipped"] = {"name": s_name, "aliases": _aliases(_null(s_aliases)), "text": _null(s_topo) or ""}
    row["state"] = "added" if state == "edited" and s_name is None else state
    if state == "deleted":
        row.update(row["shipped"])                   # a tombstone shows what Restore brings back
    row["warnings"] = warnings(row["text"])
    return row


class Legends:
    """The legends of one realm's database. query: squidbots.mysql (rows of strings); db: the realm's databases."""

    def __init__(self, query, db):
        self.query = query
        self.table = "%s.%s" % ((db or {}).get("playerbots") or "acore_playerbots", TABLE)

    def payload(self):
        limits = {"name": NAME_MAX, "alias": ALIAS_MAX, "aliases": ALIASES_MAX, "text": TEXT_MAX}
        try:
            fields = self.query("SELECT slug, name, aliases, topo, state, shipped_name, shipped_aliases, shipped_topo, "
                                "updated_at FROM %s" % self.table)
        except Exception as error:  # noqa: BLE001  CoA Bots before 3.4.1: no table yet (ERROR 1146); else the error
            text = (str(error).splitlines() or [""])[0][:160]
            return {"rows": [], "missing": "1146" in text, "error": None if "1146" in text else text, "limits": limits}
        rows = [r for r in (row_of(f) for f in fields) if r]
        def order(row):   # by name, accents aside (Élise next to Elise, not after Z)
            return unicodedata.normalize("NFKD", row["name"]).encode("ascii", "ignore").decode().lower(), row["key"]
        return {"rows": sorted(rows, key=order), "missing": False, "limits": limits}

    def _get(self, slug):
        found = self.query("SELECT slug, name, aliases, topo, state, shipped_name, shipped_aliases, shipped_topo, updated_at "
                           "FROM %s WHERE slug = %s" % (self.table, sql_value(slug)))
        return found[0] if found else None

    def change(self, action, body, now=None):
        """add / edit / delete / restore. Returns (payload, errors); errors stops the write. updated_at is always
        UNIX_TIMESTAMP() (the module's fingerprint); `now` only names an added legend (player-<epoch>)."""
        now = int(now or time.time())
        body = body if isinstance(body, dict) else {}
        slug = str(body.get("key") or "")
        if action == "add":
            legend, errors = clean(body)
            if errors:
                return None, errors
            listed = self.query("SELECT COUNT(*) FROM %s WHERE state <> 'deleted'" % self.table)
            if int(listed[0][0]) >= LISTED_MAX:
                return None, {"name": "At most %d legends: delete one first." % LISTED_MAX}
            slug, n = "player-%d" % now, 2
            while self._get(slug):
                slug, n = "player-%d-%d" % (now, n), n + 1
            self.query("INSERT INTO %s (slug, name, aliases, topo, state, shipped_name, shipped_aliases, shipped_topo, "
                       "updated_at) VALUES (%s, %s, %s, %s, 'edited', NULL, NULL, NULL, UNIX_TIMESTAMP())" % (
                           self.table, sql_value(slug), sql_value(legend["name"]), sql_value("|".join(legend["aliases"])),
                           sql_value(legend["text"])))
            return self.payload(), None
        if action not in ("edit", "delete", "restore"):
            return None, {"action": "unknown action"}
        found = self._get(slug) if SLUG_RE.match(slug) else None
        row = row_of(found) if found else None
        if row is None:
            return None, {"key": "No such legend."}
        where = " WHERE slug = %s" % sql_value(slug)
        if action == "edit":
            legend, errors = clean(body)
            if errors:
                return None, errors
            back = row.get("shipped") == legend      # edited back to the shipped text: shipped again
            self.query("UPDATE %s SET name = %s, aliases = %s, topo = %s, state = '%s', updated_at = UNIX_TIMESTAMP()%s" % (
                self.table, sql_value(legend["name"]), sql_value("|".join(legend["aliases"])), sql_value(legend["text"]),
                "shipped" if back else "edited", where))
        elif action == "delete":
            self.query("UPDATE %s SET state = 'deleted', updated_at = UNIX_TIMESTAMP()%s" % (self.table, where))
        else:
            if "shipped" not in row:
                return None, {"key": "Nothing shipped to restore."}
            self.query("UPDATE %s SET name = shipped_name, aliases = shipped_aliases, topo = shipped_topo, "
                       "state = 'shipped', updated_at = UNIX_TIMESTAMP()%s" % (self.table, where))
        return self.payload(), None

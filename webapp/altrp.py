"""Alts' personality (CoA Bots 3.5): a mood and a few words of role play for each of the player's own characters when
they play as his bots (AiPlayerbot.CoaMind.IncludeAlts). Contract fixed by CoA IA MIND (01/12, contrat-alts-35.md):

  acore_playerbots.playerbots_coa_mind_alt_rp: guid INT PK (characters.guid) | account INT (characters.account)
  | mood VARCHAR(16): one of MOODS, or empty | text VARCHAR(200) one line | state ENUM('auto','edited','off')
  | updated_at INT
The server adds a row with a random mood ('auto') the first time an alt talks to its player, never rewrites an
'edited' one, and reads the table again when its fingerprint changes (every 60 s; .coamind reload at once). A text its
reply filter refuses is ignored (the alt keeps its mood alone). Every value goes into SQL as a hex literal.
"""
from webapp.armory import sql_value
from webapp.legends import _line, warnings

TABLE = "playerbots_coa_mind_alt_rp"
MOODS = ("grumpy", "kind", "joker", "shy", "proud", "curious", "stoic", "cheerful")
TEXT_MAX = 200
LISTED_MAX = 200


def clean(body):
    """(mood, text, errors) for an edit: a mood of the list or empty, one line of TEXT_MAX characters at most."""
    body = body if isinstance(body, dict) else {}
    errors = {}
    mood = str(body.get("mood") or "")
    if mood not in MOODS:
        if mood:
            errors["mood"] = "Unknown mood."
        mood = ""
    text, too_long = _line(body.get("text"), TEXT_MAX)
    if too_long:
        errors["text"] = "At most %d characters." % TEXT_MAX
    if not mood and not text:
        errors["text"] = "Pick a mood or write a few words."
    return mood, text, errors


class AltRp:
    """The player's characters (accounts that are not bots nor the auction house) that have a profile: the server makes
    it ('auto') when the alt first talks to its player; the page lists, edits ('edited') or turns it off ('off').
    query: squidbots.mysql; db: the realm's databases (characters, auth, playerbots); bots: the bot accounts' LIKE."""

    def __init__(self, query, db, bots):
        self.query, self.db, self.bots = query, db, bots
        self.table = "%s.%s" % (db.get("playerbots") or "acore_playerbots", TABLE)

    def _alts(self, guid=None):
        where = " AND c.guid = %d" % guid if guid is not None else ""
        return self.query(
            "SELECT c.guid, c.account, c.name, c.level, c.class, c.race, a.username FROM {c}.characters c "
            "JOIN {a}.account a ON a.id = c.account WHERE a.username NOT LIKE {bots} AND a.username NOT LIKE 'AHBOT%'{w} "
            "ORDER BY a.username, c.name LIMIT {n}".format(c=self.db["characters"], a=self.db["auth"], bots=sql_value(self.bots),
                                                         w=where, n=LISTED_MAX))

    def payload(self):
        out = {"rows": [], "missing": False, "moods": list(MOODS), "limit": TEXT_MAX}
        alts = self._alts()
        try:
            rp = {r[0]: r for r in self.query("SELECT guid, mood, text, state, updated_at FROM %s" % self.table)}
        except Exception as error:  # noqa: BLE001  CoA Bots before 3.5 (or AltPersonality 0): no table (ERROR 1146)
            text = (str(error).splitlines() or [""])[0][:160]
            if "1146" not in text:
                raise
            rp, out["missing"] = {}, True
        for guid, account, name, level, cls, race, username in alts:
            row = rp.get(guid)
            if not row:
                continue        # the server makes the profile the first time the alt talks to its player
            mood, text, state, at = row[1], row[2], row[3], row[4]
            out["rows"].append({"guid": int(guid), "name": name, "level": int(level), "cls": int(cls), "race": int(race),
                                "account": username, "mood": mood if mood in MOODS else "", "text": text if text != "NULL" else "",
                                "state": state if state in ("auto", "edited", "off") else "none", "at": int(at or 0),
                                "warnings": warnings(text if text != "NULL" else "")})
        return out

    def change(self, action, body):
        """edit (mood, text) / auto (drawn again by the server) / off (no personality). (payload, errors)."""
        body = body if isinstance(body, dict) else {}
        if action not in ("edit", "auto", "off"):
            return None, {"action": "unknown action"}
        try:
            guid = int(body.get("guid"))
        except (TypeError, ValueError):
            return None, {"guid": "No such character."}
        found = self._alts(guid)
        if not found:
            return None, {"guid": "No such character."}
        account = int(found[0][1])
        if action == "edit":
            mood, text, errors = clean(body)
            if errors:
                return None, errors
            state = "edited"
        elif action == "auto":
            mood, text, state = "", "", "auto"
        else:
            mood, text, state = "", "", "off"
        # "auto": state and text only, the server draws the mood again (contract); "edit" and "off" set all three
        update = "text = '', state = 'auto'" if action == "auto" else "mood = %s, text = %s, state = '%s'" % (
            sql_value(mood), sql_value(text), state)
        self.query("INSERT INTO %s (guid, account, mood, text, state, updated_at) VALUES (%d, %d, %s, %s, '%s', UNIX_TIMESTAMP()) "
                   "ON DUPLICATE KEY UPDATE account = %d, %s, updated_at = UNIX_TIMESTAMP()" % (
                       self.table, guid, account, sql_value(mood), sql_value(text), state, account, update))
        return self.payload(), None

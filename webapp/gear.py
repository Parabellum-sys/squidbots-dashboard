"""How well the random bots are geared, by band of 10 levels: read from the database at most once an hour.

Only the bots that have played (totaltime > 0: a bot account made but never logged in has its starting kit). For each
band: bots and their average level, worn items and their average item level, empty slots, items by quality,
and the share of items the bot made itself (item_instance.creatorGuid = the bot: CoA Bots' artisans sign what they
make) or that another character made. One point a day is kept in data/<realm>/vivant-gear.json for the curves.
The same survey reads every character's gold (characters.money): one value a day, 90 days, in data/<realm>/vivant-gold.json
for the armory's gold curve.

The survey runs on a thread of its own, never while a page waits: a page gets the last one. Each query's time goes to
the dashboard's own output ("Gear survey: ... ms"), so its cost on a large realm can be read there.
"""
import json
import os
import threading
import time

EVERY = 3600            # seconds between two surveys
KEEP_DAYS = 90
# Equipment slots 0-18. Not counted as empty: the shirt (3), the off hand (16: two-handed weapons leave it empty) and the
# tabard (18). The 16 others are expected filled.
EXPECTED = (0, 1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17)


def band_of(level):
    return max(0, (int(level) - 1) // 10)


class Gear:
    def __init__(self, ctx, query, every=EVERY, say=print):
        self.ctx, self.query, self.every, self.say = ctx, query, every, say
        self.path = ctx.file("vivant-gear.json")
        try:
            saved = json.load(open(self.path, encoding="utf-8"))
        except (OSError, ValueError):
            saved = {}
        self.last = saved if isinstance(saved, dict) else {}
        # {"days": ["YYYY-MM-DD", ...], "money": {guid: [copper or None, one per day]}}: the last KEEP_DAYS days.
        self.gold_path = ctx.file("vivant-gold.json")
        try:
            gold = json.load(open(self.gold_path, encoding="utf-8"))
        except (OSError, ValueError):
            gold = {}
        ok = isinstance(gold, dict) and isinstance(gold.get("days"), list) and isinstance(gold.get("money"), dict)
        self.gold = gold if ok else {"days": [], "money": {}}
        self.running = False
        self.error = None
        self.lock = threading.Lock()
        # Figures read elsewhere (the bots' gold, the level percentiles) kept in the same daily point: set by Vivant.
        self.extra = None
        # Why the next survey starts now (set by Vivant): {"due", "world_at", "economy_at", "waited", "reason"}, logged and kept.
        self.why = None

    def due(self, now=None):
        """Whether a survey would start now (the last is `every` s old, none running)."""
        return bool(self.every and self.query and not self.running and (now or time.time()) - (self.last.get("at") or 0) >= self.every)

    def get(self, now=None, start=True):
        """The last survey and the daily points; starts a new survey in the background when the last is an hour old."""
        now = now or time.time()
        with self.lock:
            if start and self.due(now):
                self.running = True
                why, self.why = self.why, None
                if why:
                    clock = lambda at: time.strftime("%H:%M:%S", time.localtime(float(at))) if at else "-"  # noqa: E731
                    self.say("Gear survey (%s): due %s, world.at %s, economy.at %s, waited %d s, started (%s)" % (
                        self.ctx.realm.key, clock(why.get("due")), clock(why.get("world_at")), clock(why.get("economy_at")),
                        why.get("waited") or 0, why.get("reason")), flush=True)
                threading.Thread(target=self._run, args=(why,), daemon=True).start()
            return {"at": self.last.get("at"), "bands": self.last.get("bands") or [], "days": self.last.get("days") or [],
                    "maxLevel": self.last.get("maxLevel"), "maxSince": self.last.get("maxSince"), "bgToday": self.last.get("bgToday"),
                    "running": self.running, "error": self.error, "every": self.every}

    def item_levels(self):
        """{bot name: average item level worn} of the last survey ({} before the first)."""
        return self.last.get("perBot") or {}

    def gold_of(self, guid):
        """[[day, copper], ...] of one character, oldest first ([] before the first survey that saw it)."""
        with self.lock:
            values = self.gold["money"].get(str(guid)) or []
            return [[day, value] for day, value in zip(self.gold["days"], values) if value is not None]

    def _run(self, why=None):
        try:
            survey = self.survey()
            money = survey.pop("money", None)
            with self.lock:
                self.last = self._keep(survey, why)
                if money is not None:
                    self.gold = keep_gold(self.gold, time.strftime("%Y-%m-%d", time.localtime(survey["at"])), money)
                self.error = None
            self._save()
        except Exception as error:  # noqa: BLE001  the page says it, and the last survey stays
            with self.lock:
                self.error = str(error)
            self.say("Gear survey failed: %s" % error, flush=True)
        finally:
            with self.lock:
                self.running = False

    def _timed(self, label, sql):
        start = time.perf_counter()
        rows = self.query(sql)
        self.say("Gear survey (%s): %s took %d ms, %d rows" % (self.ctx.realm.key, label, (time.perf_counter() - start) * 1000,
                                                             len(rows)), flush=True)
        return rows

    def survey(self):
        db, bots = self.ctx.db, self.ctx.bot_like
        people = self._timed("bots", (
            "SELECT LEAST(FLOOR((c.level - 1) / 10), 7) band, COUNT(*), SUM(c.level) "
            "FROM {characters}.characters c JOIN {auth}.account a ON a.id = c.account "
            "WHERE a.username LIKE '{bots}' AND c.totaltime > 0 GROUP BY band").format(bots=bots, **db))
        items = self._timed("items", (
            "SELECT LEAST(FLOOR((c.level - 1) / 10), 7) band, it.Quality, COUNT(*), SUM(it.ItemLevel), "
            "SUM(ci.slot IN ({expected})), SUM(ii.creatorGuid = c.guid), SUM(ii.creatorGuid <> 0 AND ii.creatorGuid <> c.guid), "
            # the permanent enchantment is the first of item_instance.enchantments' 36 numbers (0 = none)
            "SUM(SUBSTRING_INDEX(ii.enchantments, ' ', 1) NOT IN ('0', '')) "
            "FROM {characters}.characters c JOIN {auth}.account a ON a.id = c.account "
            "JOIN {characters}.character_inventory ci ON ci.guid = c.guid AND ci.bag = 0 AND ci.slot < 19 AND ci.slot NOT IN (3, 18) "
            "JOIN {characters}.item_instance ii ON ii.guid = ci.item "
            "JOIN {world}.item_template it ON it.entry = ii.itemEntry "
            "WHERE a.username LIKE '{bots}' AND c.totaltime > 0 GROUP BY band, it.Quality").format(
                bots=bots, expected=",".join(map(str, EXPECTED)), **db))
        out = summarize(people, items)
        # Each bot's average item level worn, for the Bots page's roster (kept with the survey, not sent to Living world).
        each = self._timed("item level per bot", (
            "SELECT c.name, ROUND(AVG(it.ItemLevel), 1) "
            "FROM {characters}.characters c JOIN {auth}.account a ON a.id = c.account "
            "JOIN {characters}.character_inventory ci ON ci.guid = c.guid AND ci.bag = 0 AND ci.slot < 19 AND ci.slot NOT IN (3, 18) "
            "JOIN {characters}.item_instance ii ON ii.guid = ci.item "
            "JOIN {world}.item_template it ON it.entry = ii.itemEntry "
            "WHERE a.username LIKE '{bots}' AND c.totaltime > 0 GROUP BY c.guid").format(bots=bots, **db))
        out["perBot"] = {str(name): float(value) for name, value, *_ in each if value not in (None, "NULL", "")}
        # Every character's gold (players too: one sheet works the same for both), for the armory's curve.
        money = self._timed("gold per character", (
            "SELECT guid, money FROM {characters}.characters WHERE totaltime > 0").format(**db))
        out["money"] = {str(guid): int(value) for guid, value, *_ in money if str(value).isdigit()}
        top = self._timed("highest level", (
            "SELECT MAX(level) FROM {characters}.characters WHERE totaltime > 0").format(**db))
        out["maxLevel"] = int(top[0][0]) if top and top[0] and top[0][0] not in (None, "NULL", "") else None
        try:            # kept only with Battleground.StoreStatistics.Enable = 1; an older base may not have the table
            played = self._timed("battlegrounds today", (
                "SELECT COUNT(*) FROM {characters}.pvpstats_battlegrounds WHERE date >= CURDATE()").format(**db))
            out["bgToday"] = int(played[0][0]) if played else 0
        except Exception as error:  # noqa: BLE001
            out["bgToday"] = None
            self.say("Gear survey (%s): battlegrounds today failed: %s" % (self.ctx.realm.key, error), flush=True)
        return out

    def _keep(self, survey, why=None):
        day = time.strftime("%Y-%m-%d", time.localtime(survey["at"]))
        days = [d for d in self.last.get("days") or [] if d.get("day") != day]
        point = {"day": day, "at": survey["at"], "bg": survey.get("bgToday"), "maxLevel": survey.get("maxLevel"),
                 "bands": [{k: b[k] for k in ("band", "bots", "level", "ilvl", "empty", "self", "other", "ench") if k in b} for b in survey["bands"]]}
        try:
            point.update({k: v for k, v in (self.extra() if self.extra else {}).items() if v is not None})
        except Exception:  # noqa: BLE001  a missing file must not cost the day's point
            pass
        point.update({k: why[k] for k in ("world_at", "economy_at", "waited", "reason") if (why or {}).get(k) is not None})
        days.append(point)
        # When the highest level was first reached: the survey that first saw it (to the hour).
        since = self.last.get("maxSince")
        if survey.get("maxLevel") is not None and survey["maxLevel"] != self.last.get("maxLevel"):
            since = survey["at"] if (survey["maxLevel"] or 0) > (self.last.get("maxLevel") or 0) else None
        return dict(survey, days=days[-KEEP_DAYS:], maxSince=since)

    def _save(self):
        for path, data in ((self.path, self.last), (self.gold_path, self.gold)):
            try:
                tmp = path + ".tmp"
                with open(tmp, "w", encoding="utf-8") as handle:
                    json.dump(data, handle, separators=(",", ":"))
                os.replace(tmp, path)
            except OSError:
                pass


def keep_gold(gold, day, money):
    """The gold table with today's column set to `money` ({guid: copper}): a new day adds a column (None for those not
    seen), the same day replaces it, columns past KEEP_DAYS go, and a character absent from all kept days goes too."""
    days, table = list(gold.get("days") or []), {k: list(v) for k, v in (gold.get("money") or {}).items()}
    if days and days[-1] == day:
        for values in table.values():
            values[-1] = None
    else:
        days.append(day)
        for values in table.values():
            values.append(None)
    for guid, copper in money.items():
        values = table.get(guid)
        if values is None:
            values = table[guid] = [None] * len(days)
        values[-1] = copper
    cut = max(0, len(days) - KEEP_DAYS)
    days = days[cut:]
    table = {guid: values[cut:] for guid, values in table.items() if any(v is not None for v in values[cut:])}
    return {"days": days, "money": table}


def summarize(people, items):
    """Rows of the two queries -> one dict per band (percentages are of worn items, empty of expected slots)."""
    bands = {}
    for band, count, levels in people:
        bands[int(band)] = {"band": int(band), "from": int(band) * 10 + 1, "to": int(band) * 10 + 10, "bots": int(count),
                            "levelSum": int(levels or 0), "items": 0, "ilvlSum": 0, "filled": 0, "self": 0, "other": 0, "ench": 0,
                            "quality": {}}
    for band, quality, count, ilvl, filled, own, other, *more in items:   # more: the enchanted count (8th column)
        b = bands.get(int(band))
        if not b:
            continue
        b["items"] += int(count)
        b["ilvlSum"] += int(ilvl or 0)
        b["filled"] += int(filled or 0)
        b["self"] += int(own or 0)
        b["other"] += int(other or 0)
        b["ench"] += int((more[0] if more else 0) or 0)
        b["quality"][str(int(quality))] = b["quality"].get(str(int(quality)), 0) + int(count)
    out = []
    for key in sorted(bands):
        b = bands[key]
        bots, worn = b["bots"], b["items"]
        out.append({"band": b["band"], "from": b["from"], "to": b["to"], "bots": bots,
                    "level": round(b["levelSum"] / bots, 1) if bots else None,
                    "items": worn, "ilvl": round(b["ilvlSum"] / worn, 1) if worn else None,
                    "empty": round(100 * (1 - b["filled"] / (bots * len(EXPECTED))), 1) if bots else None,
                    "quality": b["quality"],
                    "self": round(100 * b["self"] / worn, 1) if worn else 0,
                    "other": round(100 * b["other"] / worn, 1) if worn else 0,
                    "ench": round(100 * b["ench"] / worn, 1) if worn else 0})
    return {"at": int(time.time()), "bands": out}

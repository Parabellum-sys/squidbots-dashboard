"""The realm's enchanters (CoA Bots 3.3.1, CoA Economy's artisans): who enchants most, Horde and Alliance apart, and the
rare formulas they learn.

  rare formulas   an enchanting formula (item_template class 9, subclass 8) whose spell no trainer teaches (trainer_spell,
                  npc_trainer): found in bags, bought, won on a need roll. Read once from the world database.
  ranking         every character with Enchanting (character_skills 333): its skill, how many rare formulas it knows
                  (character_spell), and with CoA Economy's order journal the orders it served and the gold they paid it.
  feed            CoA Economy's journal of formulas learned, the 20 newest rare ones.

CoA Economy's two journals (D:/CoA-Commun/tmp/coa_formula_event-schema.md, 3.3.1): coa_enchant_order, one row by order
served, and coa_formula_event, one row by formula learned beyond the trainers. A table missing (CoA Bots 3.3 or older), or
of another shape, leaves its part empty with a waiting text on the page, never an error.
"""
import threading
import time

ENCHANTING = 333
EVERY = 600                 # seconds between two readings of the ranking
TOP = 10                    # enchanters shown by faction
FEED = 20                   # rare formulas shown in the feed
RARE = 0                    # "rare" = beyond the trainers, CoA Economy's word (every quality)
BLUE = 3                    # the feed's "Blue and better" choice: its own 20 newest, not a cut of the 20 newest of all
ALLIANCE = {1, 3, 4, 7, 11}
LEARN_SPELL = 483           # the "Learning" spell of a recipe: the recipe's second spell is the one taught
ORDER_TABLE = "coa_enchant_order"       # id, enchanter, customer, team, item, entry, enchant, price, fee (copper), at: 30 days
STATS_TABLE = "coa_enchanter_stats"     # enchanter (PK), team, orders, fees, last_at: every order ever, never purged by age
FORMULA_TABLE = "coa_formula_event"     # id, owner, team (0 Alliance, 1 Horde), skill, spell, recipe, quality, how, price, at
# how: bags (had it in its bags), drawn (the daily draw), auction, vendor; need is kept for later.


def faction(race):
    return "alliance" if int(race or 0) in ALLIANCE else "horde"


def taught_spell(spell1, spell2, dbc):
    """The spell a recipe teaches: its second spell behind "Learning" (483), else the first one's learnt spell
    (Spell.dbc effect 36 LEARN_SPELL, field 116 the spell it teaches), else the first spell itself."""
    if spell1 == LEARN_SPELL:
        return spell2
    if dbc is not None and dbc.get("Spell", spell1, 71) == 36 and dbc.get("Spell", spell1, 116):
        return dbc.get("Spell", spell1, 116)
    return spell1


class Formulas:
    """{taught spell: {"item", "name", "quality"}} of the enchanting formulas no trainer teaches, read once."""

    def __init__(self, query, world, dbc=None):
        self.query, self.world, self.dbc = query, world, dbc
        self.lock, self.known = threading.Lock(), None

    def get(self):
        with self.lock:
            if self.known is None:
                self.known = self._read()
            return self.known

    def _read(self):
        try:
            taught = set()
            for table, column in (("trainer_spell", "SpellId"), ("npc_trainer", "SpellID")):
                try:
                    taught.update(int(r[0]) for r in self.query("SELECT DISTINCT %s FROM %s.%s" % (column, self.world, table)))
                except Exception:  # noqa: BLE001  one of the two trainer tables is enough
                    pass
            rows = self.query("SELECT entry, name, Quality, spellid_1, spellid_2 FROM %s.item_template "
                              "WHERE class = 9 AND subclass = 8 AND name NOT LIKE 'Z:%%'" % self.world)
        except Exception:  # noqa: BLE001  no world database: no rare formula, the page says it waits
            return {}
        out = {}
        for entry, name, quality, spell1, spell2 in rows:
            spell = taught_spell(int(spell1 or 0), int(spell2 or 0), self.dbc)
            if spell and spell not in taught:
                best = out.get(spell)
                if not best or int(quality or 0) > best["quality"]:
                    out[spell] = {"item": int(entry), "name": name, "quality": int(quality or 0)}
        return out


class Enchanters:
    def __init__(self, ctx, query, formulas, every=EVERY):
        self.ctx, self.query, self.formulas, self.every = ctx, query, formulas, every
        self.lock, self.last, self.at, self.tables = threading.Lock(), None, 0.0, {}

    def get(self, now=None):
        now = now or time.time()
        with self.lock:
            if self.last is None or now - self.at >= self.every:
                self.last, self.at = self.read(now), now
            return self.last

    def _has(self, table):
        try:
            rows = self.query("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = '%s' AND table_name = '%s'"
                              % (self.ctx.db["characters"], table))
            return bool(rows and int(rows[0][0]))
        except Exception:  # noqa: BLE001
            return False

    def read(self, now):
        db, bots = self.ctx.db, getattr(self.ctx, "bot_like", "RNDBOT%")
        rare = self.formulas.get()
        stats = self._has(STATS_TABLE)
        out = {"at": int(now), "orders": stats or self._has(ORDER_TABLE), "journal": self._has(FORMULA_TABLE),
               "formulas": sum(1 for f in rare.values() if f["quality"] >= RARE),
               "horde": [], "alliance": [], "count": {"horde": 0, "alliance": 0}, "feed": []}
        try:
            people = self.query(
                "SELECT c.guid, c.name, c.race, c.class, c.level, s.value, a.username LIKE '{bots}' "
                "FROM {characters}.character_skills s JOIN {characters}.characters c ON c.guid = s.guid "
                "JOIN {auth}.account a ON a.id = c.account WHERE s.skill = {skill} AND s.value > 0".format(bots=bots, skill=ENCHANTING, **db))
        except Exception as error:  # noqa: BLE001  the page says it, never a broken tab
            out["error"] = str(error)
            return out
        known = {}
        blue = sorted(s for s, f in rare.items() if f["quality"] >= RARE)
        if blue and people:
            try:
                known = {int(g): int(n) for g, n in self.query(
                    "SELECT cs.guid, COUNT(*) FROM {characters}.character_spell cs JOIN {characters}.character_skills s "
                    "ON s.guid = cs.guid AND s.skill = {skill} WHERE cs.spell IN ({spells}) GROUP BY cs.guid".format(
                        skill=ENCHANTING, spells=",".join(map(str, blue)), **db))}
            except Exception:  # noqa: BLE001
                known = {}
        served = {}
        if out["orders"]:
            try:
                # The totals of CoA Economy's stats table (all time); before it, the 30 days of orders kept in detail.
                served = {int(g): (int(n), int(f or 0)) for g, n, f in self.query(
                    ("SELECT enchanter, orders, fees FROM {characters}.{table}" if stats else
                     "SELECT enchanter, COUNT(*), SUM(fee) FROM {characters}.{table} GROUP BY enchanter").format(
                        table=STATS_TABLE if stats else ORDER_TABLE, **db))}
            except Exception:  # noqa: BLE001  another shape: the orders wait for the schema
                out["orders"] = False
        rows = []
        for guid, name, race, cls, level, skill, bot in people:
            guid = int(guid)
            orders, fees = served.get(guid, (0, 0))
            rows.append({"name": name, "faction": faction(race), "race": int(race), "cls": int(cls), "level": int(level),
                         "skill": int(skill), "rare": known.get(guid, 0), "orders": orders if out["orders"] else None,
                         "fees": fees if out["orders"] else None, "bot": bool(int(bot or 0))})
        rows.sort(key=lambda r: (-(r["orders"] or 0), -(r["fees"] or 0), -r["rare"], -r["skill"], r["name"]))
        for side in ("horde", "alliance"):
            mine = [r for r in rows if r["faction"] == side]
            out["count"][side] = len(mine)
            out[side] = mine[:TOP]
        if out["journal"]:
            out["feed"] = self._feed(rare)
            out["feedBlue"] = self._feed(rare, least=BLUE)
        return out

    def _feed(self, rare, keep=FEED, least=RARE):
        """The newest rare formulas learned (CoA Economy's journal), newest first."""
        db = self.ctx.db
        try:
            rows = self.query(
                "SELECT f.at, c.name, f.team, f.spell, IFNULL(it.name, ''), f.quality, f.how, f.price, a.username LIKE '{bots}' "
                "FROM {characters}.{table} f JOIN {characters}.characters c ON c.guid = f.owner "
                "JOIN {auth}.account a ON a.id = c.account LEFT JOIN {world}.item_template it ON it.entry = f.recipe "
                "WHERE f.skill = {skill} AND f.quality >= {rare} ORDER BY f.id DESC LIMIT {keep}".format(
                    table=FORMULA_TABLE, skill=ENCHANTING, rare=int(least), keep=int(keep), bots=getattr(self.ctx, "bot_like", "RNDBOT%"), **db))
        except Exception:  # noqa: BLE001  another shape: the feed waits for the schema
            return []
        feed = []
        for at, name, team, spell, recipe, quality, how, price, bot in rows:
            formula = rare.get(int(spell or 0), {})
            feed.append({"at": int(at), "name": name, "faction": "horde" if int(team or 0) == 1 else "alliance",
                         "formula": recipe or formula.get("name") or "Spell #%d" % int(spell or 0),
                         "quality": int(quality or 0), "how": how or "", "price": int(price or 0),
                         "bot": bool(int(bot or 0))})
        return feed


def sheet_part(query, ctx_db, guid, formulas, orders_table_there, dbc=None):
    """An enchanter's armory part: its skill, the rare formulas it knows, the last orders it served. None for a character
    without Enchanting."""
    try:
        skill = query("SELECT value FROM {characters}.character_skills WHERE guid = {guid} AND skill = {skill}".format(
            guid=int(guid), skill=ENCHANTING, **ctx_db))
        if not skill or not int(skill[0][0] or 0):
            return None
    except Exception:  # noqa: BLE001  no skill table, or another shape: no enchanter part
        return None
    rare = formulas.get()
    part = {"skill": int(skill[0][0]), "rare": [], "orders": None}
    if rare:
        try:
            known = [int(r[0]) for r in query("SELECT spell FROM {characters}.character_spell WHERE guid = {guid} AND spell IN ({spells})".format(
                guid=int(guid), spells=",".join(map(str, sorted(rare))), **ctx_db))]
        except Exception:  # noqa: BLE001
            known = []
        part["rare"] = sorted((rare[s] for s in known if s in rare), key=lambda f: (-f["quality"], f["name"]))
    if orders_table_there:
        try:
            part["orders"] = [{"at": int(at), "customer": customer or "", "name": name or "Item %d" % int(entry or 0),
                               "quality": int(quality or 0), "fee": int(fee or 0),
                               "enchant": (dbc.text("SpellItemEnchantment", int(enchant or 0), 14) if dbc else "") or "Enchantment #%d" % int(enchant or 0)}
                              for at, customer, entry, name, quality, enchant, fee in query(
                "SELECT o.at, c.name, o.entry, it.name, it.Quality, o.enchant, o.fee FROM {characters}.{table} o "
                "LEFT JOIN {characters}.characters c ON c.guid = o.customer LEFT JOIN {world}.item_template it ON it.entry = o.entry "
                "WHERE o.enchanter = {guid} ORDER BY o.at DESC LIMIT 10".format(table=ORDER_TABLE, guid=int(guid), **ctx_db))]
        except Exception:  # noqa: BLE001  another shape: the orders wait for the schema
            part["orders"] = None
    return part


def demo(now):
    """Made-up enchanters for the dashboard's test realm only (vivantDemo)."""
    names = {"horde": [("Zul'jin", 2, 3, 80, 450, 14, 212, 8_530_000), ("Thrakka", 5, 8, 72, 405, 9, 140, 4_120_000),
                       ("Gorvash", 6, 11, 65, 375, 6, 88, 2_310_000), ("Sivra", 10, 5, 60, 300, 3, 41, 960_000)],
             "alliance": [("Elyndra", 4, 11, 80, 450, 17, 251, 9_870_000), ("Borin", 3, 2, 76, 425, 11, 160, 5_040_000),
                          ("Marwen", 1, 8, 70, 400, 7, 97, 2_750_000), ("Taliah", 7, 9, 58, 285, 2, 30, 610_000)]}
    out = {"at": int(now), "orders": True, "journal": True, "formulas": 312, "demo": True, "count": {"horde": 37, "alliance": 41}}
    for side, rows in names.items():
        out[side] = [{"name": n, "faction": side, "race": race, "cls": cls, "level": lvl, "skill": skill, "rare": rare, "orders": orders,
                      "fees": fees, "bot": True} for n, race, cls, lvl, skill, rare, orders, fees in rows]
    feed = [("Elyndra", "alliance", "Formula: Enchant Weapon - Crusader", 3, "need", 0),
            ("Zul'jin", "horde", "Formula: Enchant Weapon - Mongoose", 4, "auction", 1_250_000),
            ("Borin", "alliance", "Formula: Enchant Bracer - Healing", 3, "bags", 0),
            ("Thrakka", "horde", "Formula: Enchant Weapon - Fiery Weapon", 3, "vendor", 120_000),
            ("Marwen", "alliance", "Formula: Enchant Weapon - Lifestealing", 3, "drawn", 0)]
    out["feed"] = [{"at": int(now - 1800 * (i + 1)), "name": n, "faction": f, "formula": formula, "quality": q, "how": how, "price": price, "bot": True}
                   for i, (n, f, formula, q, how, price) in enumerate(feed)]
    out["feedBlue"] = [f for f in out["feed"] if f["quality"] >= BLUE]
    return out

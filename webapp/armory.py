"""The armory: find a character, bot or player, and open its sheet: gear, stats, professions, achievements.

Where each part comes from:

  search        characters.characters, by the start of the name. Bots are the characters of the RNDBOT<n>
                accounts (mod-playerbots); a bot shows its zone, a player never does.
  gear          characters.character_inventory: bag 0, slots 0 to 18 are what the character wears.
                Each row points to characters.item_instance (the copy of the item this character owns:
                its enchantments and random suffix), which points to world.item_template (the item
                itself: name, quality, item level, stats, armour, damage).
  enchantments  item_instance.enchantments is 36 numbers, 3 per enchantment slot (id, duration,
                charges). Slot 0 is the permanent enchantment, slots 2 to 4 the gems in the sockets.
                Their text is in SpellItemEnchantment.dbc.
  suffix        item_instance.randomPropertyId: positive, a row of ItemRandomProperties.dbc
                ("of the Bear"); negative, a row of ItemRandomSuffix.dbc.
  stats         characters.character_stats, which the server fills only when worldserver.conf asks it
                to (PlayerSave.Stats.MinLevel above 0). Without it, the sheet adds up the gear.
  professions   characters.character_skills, named and sorted by SkillLine.dbc (category 11 are the
                professions, 9 the secondary skills such as Cooking or Riding).
  achievements  characters.character_achievement, named from Achievement.dbc.

The database is read with the dashboard's own mysql client (squidbots.py's mysql()). What a visitor
types never goes into the SQL text as such: a name must be letters (one space at most), and it is sent as a hex
literal (X'...'), which no input can break out of. Numbers are formatted as integers.

Without the server's DBC files the sheet still opens: names fall back to numbers ("Achievement #6"),
the main professions keep their names from the table below, and the page says names are missing.
Icons (icons.py): the name from world.itemdisplayinfo_dbc or ItemDisplayInfo.dbc, the picture from a local
client, else from wow.zamimg.com in the browser ("webIcons": false turns that off), else the quality frame.
"""
import time
import re

from . import enchanters
from .dbc import Tables
from .icons import Icons

RACES = {1: "Human", 2: "Orc", 3: "Dwarf", 4: "Night Elf", 5: "Undead", 6: "Tauren", 7: "Gnome",
         8: "Troll", 10: "Blood Elf", 11: "Draenei"}
ALLIANCE = {1, 3, 4, 7, 11}
BOT_ACCOUNTS = "RNDBOT%"          # mod-playerbots' random bots all live on RNDBOT<n> accounts
# Letters, and one space between two words: CoA Bots gives its bots a surname ("Gangarna Bot", CoaBotSurname).
NAME_RE = re.compile(r"^[^\W\d_]{2,20}(?: [^\W\d_]{1,20})?$")

SLOTS = ["Head", "Neck", "Shoulder", "Shirt", "Chest", "Waist", "Legs", "Feet", "Wrist", "Hands",
         "Finger", "Finger", "Trinket", "Trinket", "Back", "Main hand", "Off hand", "Ranged", "Tabard"]
NOT_IN_AVERAGE = {3, 18}          # the shirt and the tabard do not count in the average item level

# ItemModType: what the stat_type columns of item_template mean.
STAT_NAMES = {
    0: "Mana", 1: "Health", 3: "Agility", 4: "Strength", 5: "Intellect", 6: "Spirit", 7: "Stamina",
    12: "Defense rating", 13: "Dodge rating", 14: "Parry rating", 15: "Block rating",
    16: "Melee hit rating", 17: "Ranged hit rating", 18: "Spell hit rating",
    19: "Melee critical strike rating", 20: "Ranged critical strike rating", 21: "Spell critical strike rating",
    28: "Melee haste rating", 29: "Ranged haste rating", 30: "Spell haste rating",
    31: "Hit rating", 32: "Critical strike rating", 35: "Resilience rating", 36: "Haste rating",
    37: "Expertise rating", 38: "Attack power", 39: "Ranged attack power", 41: "Healing", 42: "Spell damage",
    43: "Mana per 5 sec.", 44: "Armor penetration rating", 45: "Spell power", 46: "Health per 5 sec.",
    47: "Spell penetration", 48: "Block value",
}
PRIMARY = (7, 4, 3, 5, 6)          # shown first, in the game's own order

# The professions (True) and secondary skills (False) of 3.3.5, for a server without SkillLine.dbc.
SKILLS = {171: ("Alchemy", True), 164: ("Blacksmithing", True), 333: ("Enchanting", True),
          202: ("Engineering", True), 182: ("Herbalism", True), 773: ("Inscription", True),
          755: ("Jewelcrafting", True), 165: ("Leatherworking", True), 186: ("Mining", True),
          393: ("Skinning", True), 197: ("Tailoring", True), 185: ("Cooking", False),
          129: ("First Aid", False), 356: ("Fishing", False), 762: ("Riding", False)}

ITEM_COLUMNS = ("it.name, it.Quality, it.ItemLevel, it.RequiredLevel, it.InventoryType, it.armor, "
                "it.dmg_min1, it.dmg_max1, it.delay, "
                + ", ".join("it.stat_type%d, it.stat_value%d" % (i, i) for i in range(1, 11)) + ", it.displayid")
CHARACTER_COLUMNS = ("c.name, c.race, c.class, c.gender, c.level, c.zone, "
                     "TRIM(IFNULL(s.data, '0')), g.name, c.online, c.totaltime, a.username LIKE ")


def game_case(text):
    """A name written the way the game stores it, "Gangarna Bot": characters.name compares case and all."""
    return " ".join(word[:1].upper() + word[1:].lower() for word in (text or "").split(" ") if word)


class NotFound(Exception):
    pass


class BadRequest(Exception):
    pass


def sql_value(value):
    """A value as SQL text: an integer as is, a string as a hex literal (nothing in it can end the literal)."""
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise TypeError("only int and str go into a query")
    if isinstance(value, int):
        return str(int(value))
    # An introducer, not CONVERT(): the literal then takes the column's collation instead of clashing with it.
    return "_utf8mb4 X'%s'" % value.encode("utf-8").hex() if value else "''"


def build(sql, args=()):
    """`sql` with each %s replaced by its value from `args`, through sql_value()."""
    parts = sql.split("%s")
    if len(parts) != len(args) + 1:
        raise ValueError("%d placeholders for %d values" % (len(parts) - 1, len(args)))
    out = [parts[0]]
    for value, part in zip(args, parts[1:]):
        out += [sql_value(value), part]
    return "".join(out)


def _null(value):
    """mysql -B writes NULL for a missing value."""
    return None if value in (None, "NULL") else value


def _int(value):
    try:
        return int(float(_null(value) or 0))
    except ValueError:
        return 0


def _enchant_ids(text):
    numbers = [int(n) for n in (_null(text) or "").split() if n.lstrip("-").isdigit()]
    numbers += [0] * (36 - len(numbers))
    return numbers[0::3]          # one id per enchantment slot


class Armory:
    def __init__(self, query, databases, names, dbc_dir, icons_dir, client_dir, web_icons=True, search_client=True,
                 bot_accounts=BOT_ACCOUNTS, gold=None):
        """`query(sql)` returns rows of strings (squidbots.py's mysql()). `names()` returns
        (classes, specs, zones): the dashboard's own lookup tables."""
        self.query, self.names = query, names
        self.bot_accounts = bot_accounts       # the realm's own bot accounts (RNDWC% on the Wildcard realm, say)
        self.chars, self.auth, self.world = databases["characters"], databases["auth"], databases["world"]
        self.dbc = Tables(dbc_dir)
        self.icons = Icons(icons_dir, client_dir, self.dbc, web=web_icons, search=search_client)
        self.tables = {}                    # {table: (checked at, whether it exists)}: CoA Bots' own tables, checked every 10 min
        self.gold = gold                    # gold(guid) -> [[day, copper], ...]: the daily survey's values (Gear.gold_of)
        self.formulas = enchanters.Formulas(query, self.world, self.dbc)    # the rare enchanting formulas, read once

    def rows(self, sql, args=()):
        return self.query(build(sql, args))

    def _has(self, table):
        """Whether characters.<table> exists, asked of information_schema at most every 10 minutes."""
        now = time.time()
        at, found = self.tables.get(table, (0.0, False))
        if now - at > 600:
            try:
                rows = self.rows("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = %s "
                                 "AND table_name = %s", (self.chars, table))
                found = bool(rows and _int(rows[0][0]))
            except Exception:  # noqa: BLE001
                found = False
            self.tables[table] = (now, found)
        return found

    def _origins(self, guid):
        """{slot: (source, detail)} from characters.coa_item_origin (CoA Bots 3.3: item = item_instance.guid,
        source = loot|dungeon|raid|quest|vendor|auction|start|dungeonsim (3.3.1: loot = the open world; also craft|selfcraft|
        mail|trade|guildbank|invasion), detail = the creature, vendor or map), {} without it."""
        if not self._has("coa_item_origin"):
            return {}
        try:
            rows = self.rows("SELECT ci.slot, o.source, o.detail FROM {c}.character_inventory ci "
                             "JOIN {c}.coa_item_origin o ON o.item = ci.item "
                             "WHERE ci.guid = %s AND ci.bag = 0 AND ci.slot < 19".format(c=self.chars), (guid,))
        except Exception:  # noqa: BLE001  a table of another shape: the sheet shows what it knew before
            return {}
        return {_int(r[0]): (_null(r[1]) or "", _int(r[2])) for r in rows}

    def _events(self, guid, keep=10):
        """The character's last `keep` equipment events, newest first, or None on a server that keeps none.
        CoA Bots 3.3.1: characters.coa_item_event, one row per piece put on or enchantment changed (kind equip|enchant;
        an equip's source as coa_item_origin's, craft and selfcraft included; an enchant's detail = the enchantment;
        kind regear, source autogear: one auto-gear pass of a bot, detail = how many pieces it changed). CoA Bots 3.3 has only
        coa_item_origin: when each piece still owned was first put on ("from": "origin"), a shorter story."""
        if self._has("coa_item_event"):
            # D:/CoA-Commun/tmp/coa_item_event-schema.md (Monde, 25/11): newest by id; an equip with source '' takes the
            # piece's coa_item_origin source.
            origin = self._has("coa_item_origin")
            sql, kind = ("SELECT e.at, e.kind, e.entry, " + ("IF(e.source = '', IFNULL(o.source, ''), e.source)" if origin else "e.source")
                         + ", e.detail, IFNULL(it.name, ''), IFNULL(it.Quality, 0) "
                         "FROM {c}.coa_item_event e LEFT JOIN {w}.item_template it ON it.entry = e.entry "
                         + ("LEFT JOIN {c}.coa_item_origin o ON o.item = e.item " if origin else "")
                         + "WHERE e.owner = %s ORDER BY e.id DESC LIMIT %s"), "event"
        elif self._has("coa_item_origin"):
            sql, kind = ("SELECT o.at, 'equip', o.entry, o.source, o.detail, IFNULL(it.name, ''), IFNULL(it.Quality, 0) "
                         "FROM {c}.coa_item_origin o LEFT JOIN {w}.item_template it ON it.entry = o.entry "
                         "WHERE o.owner = %s ORDER BY o.at DESC LIMIT %s"), "origin"
        else:
            return None
        try:
            rows = self.rows(sql.format(c=self.chars, w=self.world), (guid, keep))
        except Exception:  # noqa: BLE001  a table of another shape: no block rather than a broken sheet
            return None
        out = []
        for at, what, entry, source, detail, name, quality in rows:
            event = {"at": _int(at), "kind": _null(what) or "", "entry": _int(entry), "name": _null(name) or "Item %d" % _int(entry),
                     "quality": _int(quality), "source": _null(source) or ""}
            if event["kind"] == "regear":          # one auto-gear pass of a bot: item 0, entry 0, detail = pieces changed
                event.update(name="", count=_int(detail))
            elif event["kind"] == "enchant" and _int(detail):
                event["enchantId"] = _int(detail)
                event["enchant"] = self.dbc.text("SpellItemEnchantment", _int(detail), 14) or "Enchantment #%d" % _int(detail)
            elif event["source"] == "gift" and _int(detail):
                event["giverGuid"] = _int(detail)
            out.append(event)
        return {"from": kind, "rows": out}

    def _enchanted_by(self, guid, gear, events, orders_there):
        """Enchanted by <name>: a piece's enchantment, and an "enchant" line of the latest changes, put on by an enchanter
        bot's order (CoA Economy's coa_enchant_order: the customer, the item's entry, the enchantment). The ids used to
        match are dropped either way."""
        orders = []
        if orders_there:
            try:
                orders = [(_int(e), _int(n), _int(a), _null(name)) for e, n, a, name in self.rows(
                    "SELECT o.entry, o.enchant, o.at, c.name FROM {c}.coa_enchant_order o "
                    "LEFT JOIN {c}.characters c ON c.guid = o.enchanter "
                    "WHERE o.customer = %s ORDER BY o.at DESC LIMIT 60".format(c=self.chars), (guid,))]
            except Exception:  # noqa: BLE001  another shape: no name, the enchantment alone
                orders = []
        for piece in gear:
            wanted = (piece.get("entry"), piece.pop("enchantId", 0))
            name = next((n for e, x, _, n in orders if (e, x) == wanted and n), None) if wanted[1] else None
            if name:
                piece["enchantedBy"] = name
        for event in events:
            wanted = (event.get("entry"), event.pop("enchantId", 0))
            if event.get("source") == "artisan" and wanted[1]:
                name = next((n for e, x, a, n in orders if (e, x) == wanted and abs(a - event["at"]) <= 300 and n), None)
                if name:
                    event["enchantedBy"] = name

    def _name_givers(self, things):
        """A gift (CoA SquidBot's CoaAltGive: a piece given by another character of the same player, detail = the giver's
        guid): its giver's name as "giver", none when the character is gone (the page then reads a gift alone)."""
        wanted = {t.get("giverGuid") or t.get("originDetail") for t in things if (t.get("origin") or t.get("source")) == "gift"} - {None, 0}
        if not wanted:
            return
        try:
            names = {_int(g): _null(n) for g, n in self.rows("SELECT guid, name FROM {c}.characters WHERE guid IN ({ids})".format(
                c=self.chars, ids=",".join(str(_int(g)) for g in sorted(wanted))))}
        except Exception:  # noqa: BLE001  a name is a comfort: the gift alone
            return
        for t in things:
            name = names.get(t.pop("giverGuid", None) or (t.get("originDetail") if t.get("origin") == "gift" else None))
            if name:
                t["giver"] = name

    def status(self):
        """What the page can show besides the database: names from the DBC files, where icons come from."""
        return {"names": self.dbc.has("SkillLine") and self.dbc.has("Achievement"),
                "icons": self._icon_sources()}

    def _icon_sources(self):
        return {"local": self.icons.local, "web": self.icons.web}

    def _icon_names(self, display_ids):
        """{display id: icon name}: world.itemdisplayinfo_dbc first (CoA's custom looks are there), then
        ItemDisplayInfo.dbc for the rest. A server without the table just uses the file."""
        names = {}
        ids = sorted({i for i in display_ids if i > 0})
        if ids:
            try:
                for display, icon in self.query("SELECT ID, InventoryIcon_1 FROM {w}.itemdisplayinfo_dbc WHERE ID IN ({ids})"
                                                .format(w=self.world, ids=", ".join(str(int(i)) for i in ids))):
                    icon = (_null(icon) or "").strip().lower()
                    if icon:
                        names[_int(display)] = icon
            except Exception:  # noqa: BLE001  no such table on this server
                pass
        self.icons.remember(names.values())
        for display in ids:
            if display not in names:
                icon = self.icons.name_for(display)
                if icon:
                    names[display] = icon
        return names

    def _joins(self):
        return ("FROM {c}.characters c JOIN {a}.account a ON a.id = c.account "
                "LEFT JOIN {c}.character_settings s ON s.guid = c.guid AND s.source = 'core.ascension_active_spec' "
                "LEFT JOIN {c}.guild_member gm ON gm.guid = c.guid "
                "LEFT JOIN {c}.guild g ON g.guildid = gm.guildid ").format(c=self.chars, a=self.auth)

    def _character(self, row):
        classes, specs, zones = self.names()
        name, race, cls, _gender, level, zone, spec, guild, online, played, is_bot = row[:11]
        race, cls, spec, is_bot = _int(race), _int(cls), _int(spec), _int(is_bot) == 1
        out = {"name": name, "race": RACES.get(race, "Race %s" % race), "class": classes.get(cls, str(cls)),
               "spec": specs.get("%d:%d" % (cls, spec), "") if spec else "", "level": _int(level),
               "faction": "alliance" if race in ALLIANCE else "horde", "guild": _null(guild) or "",
               "online": _int(online) == 1, "hours": round(_int(played) / 3600.0, 1), "bot": is_bot}
        if is_bot:
            out["zone"] = (zones or {}).get(_int(zone), "")
        return out

    def search(self, text):
        """Characters whose name starts with `text`, the exact name first."""
        text = game_case(text)
        if not NAME_RE.match(text):
            raise BadRequest("Type at least two letters of a character name.")
        rows = self.rows("SELECT " + CHARACTER_COLUMNS + "%s " + self._joins()
                         + "WHERE c.name LIKE %s ORDER BY c.name = %s DESC, c.level DESC LIMIT 25",
                         (self.bot_accounts, text + "%", text))
        return {"characters": [self._character(row) for row in rows]}

    def sheet(self, name):
        name = game_case(name)
        if not NAME_RE.match(name):
            raise BadRequest("A character name is letters, with one space at most.")
        found = self.rows("SELECT c.guid, c.money, " + CHARACTER_COLUMNS + "%s " + self._joins() + "WHERE c.name = %s",
                          (self.bot_accounts, name))
        if not found:
            raise NotFound("No character by that name.")
        guid = _int(found[0][0])
        sheet = self._character(found[0][2:])
        # Gold: as of the character's last save (a few minutes behind for one online), and one value a day since the
        # dashboard has been surveying (the Gear survey, 90 days).
        sheet["money"] = _int(found[0][1])
        try:
            sheet["moneyDays"] = self.gold(guid) if self.gold else []
        except Exception:  # noqa: BLE001
            sheet["moneyDays"] = []
        dbc = self.dbc
        inventory = self.rows(
            "SELECT ci.slot, ii.itemEntry, ii.enchantments, ii.randomPropertyId, " + ITEM_COLUMNS + ", "
            "ii.creatorGuid, IFNULL(maker.name, '') "
            "FROM {c}.character_inventory ci JOIN {c}.item_instance ii ON ii.guid = ci.item "
            "LEFT JOIN {w}.item_template it ON it.entry = ii.itemEntry "
            "LEFT JOIN {c}.characters maker ON maker.guid = ii.creatorGuid AND ii.creatorGuid <> 0 "
            "WHERE ci.guid = %s AND ci.bag = 0 AND ci.slot < 19 ORDER BY ci.slot"
            .format(c=self.chars, w=self.world), (guid,))
        icon_names = self._icon_names(_int(row[4 + 29]) for row in inventory)
        origins = self._origins(guid)

        # ---- gear
        gear, levels, totals, armour = [], [], {}, 0
        for row in inventory:
            slot, entry, enchantments, random_id = _int(row[0]), _int(row[1]), row[2], _int(row[3])
            item = row[4:]
            item_name = _null(item[0])
            quality, item_level, required, item_armour = (_int(v) for v in (item[1], item[2], item[3], item[5]))
            dmg_min, dmg_max, delay = _int(item[6]), _int(item[7]), _int(item[8])
            stats = []
            for i in range(10):
                kind, value = _int(item[9 + 2 * i]), _int(item[10 + 2 * i])
                if value:
                    stats.append({"name": STAT_NAMES.get(kind, "Stat %d" % kind), "value": value})
                    totals[kind] = totals.get(kind, 0) + value
            armour += item_armour
            suffix = (dbc.text("ItemRandomProperties", random_id, 7) if random_id > 0
                      else dbc.text("ItemRandomSuffix", -random_id, 1) if random_id < 0 else "")
            enchant_ids = _enchant_ids(enchantments)
            piece = {
                "slot": slot, "slotName": SLOTS[slot] if slot < len(SLOTS) else str(slot), "entry": entry,
                "name": (item_name or "Item %d" % entry) + (" " + suffix if suffix else ""),
                "quality": quality, "itemLevel": item_level, "requiredLevel": required,
                "armor": item_armour, "stats": stats,
                "enchant": (dbc.text("SpellItemEnchantment", enchant_ids[0], 14) or "Enchantment #%d" % enchant_ids[0])
                if enchant_ids[0] else "",
                "enchantId": enchant_ids[0],       # matched with an enchanter's order (_enchanted_by), then dropped
                "gems": [dbc.text("SpellItemEnchantment", g, 14) or "Gem" for g in enchant_ids[2:5] if g],
                # The icon's file name for the item's look; the page asks icons/<name>.png, then the web.
                "icon": icon_names.get(_int(item[29]), ""),
            }
            # Where the piece came from. Only a crafted one says it today: its creator (CoA Bots' artisans sign what
            # they make). Loot, quests, the auction house, a trade or equipment given at creation: not kept anywhere yet.
            creator = _int(row[-2])
            piece["origin"] = "self" if creator and creator == guid else "crafted" if creator else "unknown"
            if creator and creator != guid:
                piece["crafter"] = _null(row[-1]) or None
            if piece["origin"] == "unknown" and slot in origins and origins[slot][0]:
                piece["origin"], detail = origins[slot]
                if detail:
                    piece["originDetail"] = detail
            if dmg_max:
                piece["damage"] = [dmg_min, dmg_max]
                piece["speed"] = round(delay / 1000.0, 2)
            gear.append(piece)
            if slot not in NOT_IN_AVERAGE and item_level:
                levels.append(item_level)
        sheet["gear"] = gear
        sheet["itemLevel"] = round(sum(levels) / len(levels)) if levels else 0

        # ---- stats: saved by the server if it is told to, otherwise added up from the gear
        saved = self.rows("SELECT maxhealth, strength, agility, stamina, intellect, spirit, armor, attackPower, "
                          "spellPower, critPct, dodgePct, parryPct, blockPct, resilience "
                          "FROM {c}.character_stats WHERE guid = %s".format(c=self.chars), (guid,))
        if saved:
            keys = ("Health", "Strength", "Agility", "Stamina", "Intellect", "Spirit", "Armor", "Attack power",
                    "Spell power", "Critical strike %", "Dodge %", "Parry %", "Block %", "Resilience")
            values = []
            for key, value in zip(keys, saved[0]):
                number = float(_null(value) or 0)
                if number:
                    values.append({"name": key, "value": round(number, 2) if "%" in key else int(number)})
            sheet["stats"] = {"source": "saved", "values": values}
        else:
            order = list(PRIMARY) + sorted(k for k in totals if k not in PRIMARY)
            values = [{"name": "Armor", "value": armour}] if armour else []
            values += [{"name": STAT_NAMES.get(k, "Stat %d" % k), "value": totals[k]} for k in order if totals.get(k)]
            sheet["stats"] = {"source": "gear", "values": values}

        # ---- professions and secondary skills
        skills, with_skill_names = [], dbc.has("SkillLine")
        for skill, value, maximum in self.rows("SELECT skill, value, max FROM {c}.character_skills WHERE guid = %s"
                                               .format(c=self.chars), (guid,)):
            skill = _int(skill)
            if with_skill_names:
                category, skill_name = dbc.get("SkillLine", skill, 1), dbc.text("SkillLine", skill, 3)
                if category not in (9, 11) or "Racial" in skill_name:
                    continue
                profession = category == 11
            elif skill in SKILLS:
                skill_name, profession = SKILLS[skill]
            else:
                continue
            skills.append({"name": skill_name or "Skill %d" % skill, "value": _int(value), "max": _int(maximum),
                           "profession": profession})
        skills.sort(key=lambda s: (not s["profession"], s["name"]))
        sheet["skills"] = skills

        # ---- achievements
        earned = self.rows("SELECT achievement, date FROM {c}.character_achievement WHERE guid = %s "
                           "ORDER BY date DESC".format(c=self.chars), (guid,))
        with_achievements = dbc.has("Achievement")
        sheet["achievements"] = {
            "count": len(earned),
            # Points live in Achievement.dbc only: without it they are unknown, not zero.
            "points": sum(dbc.get("Achievement", _int(a), 39) for a, _ in earned) if with_achievements else None,
            "latest": [{"id": _int(a), "name": dbc.text("Achievement", _int(a), 4) or "Achievement #%d" % _int(a),
                        "at": _int(d)} for a, d in earned[:8]],
        }
        events = self._events(guid)
        if events is not None:
            sheet["events"] = events
        self._name_givers(gear + (events or {}).get("rows", []))
        # An enchanter (CoA Bots 3.3.1): its skill, the formulas no trainer teaches that it knows, the last orders it served.
        orders_there = self._has(enchanters.ORDER_TABLE)
        enchanting = enchanters.sheet_part(self.query, {"characters": self.chars, "world": self.world}, guid, self.formulas,
                                           orders_there, self.dbc)
        if enchanting:
            sheet["enchanting"] = enchanting
        self._enchanted_by(guid, gear, (events or {}).get("rows", []), orders_there)
        sheet["names"] = with_skill_names and with_achievements
        sheet["icons"] = self._icon_sources()
        return sheet

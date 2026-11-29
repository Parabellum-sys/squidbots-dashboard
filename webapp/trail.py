"""What became of each epic a bot found (CoA Economy 3.4, item trail): looted, equipped, put up at the auction house,
sold, expired, sold to a vendor, disenchanted or destroyed.

The module writes one line of events.jsonl per step, kind "item" (CoA Economy for CoA Bots 3.4, format fixed by
tests/coa_item_trail_rules.cpp):
    {"at": 1764300000, "kind": "item", "bot": "Bollaine", "text": "step=sold id=2825 guid=4812345 copper=325000 by=player name=Bow of Searing Arrows"}
The name comes last since it holds spaces. guid ties the steps of one item together. A piece taken off after being worn writes "unworn" (CoA Economy final 8). Since the module follows the
rares too (ItemTrail.MinQuality 3), a line may carry q=3|4|5 before name=; without it the quality comes from
item_template. Any other field the module adds later is ignored. events.jsonl turns over at 5 MB
and only events.jsonl.1 is kept: a sale days after the loot can fall two turns later, so the trail is kept here, on
disk, read on from where it stopped. A module before 3.4 writes no such line: no trail, no badge, nothing else changes.
"""
import json
import os
import time

STEPS = ("looted", "equipped", "unworn", "listed", "sold", "expired", "vendor", "disenchanted", "destroyed")
KEEP_DAYS = 30          # a trail with no step for this long is forgotten
KEEP_MOST = 20000       # trails kept at most, the newest
MATCH_S = 300           # a find of BotLoot.log and its "looted" step: the same bot, the same item, this close in time
FIRST_SPAN = 6 * 1024 * 1024    # a first reading: about the whole of each file (they turn over at 5 MB)
BOE = 2                 # item_template.bonding: bound when equipped


def parse(text):
    """The "text" of an item line as a dict, or None. Fields key=value separated by a space, name= last, to the end."""
    head, sep, name = str(text or "").partition(" name=")
    if not sep and str(text or "").startswith("name="):
        head, name = "", str(text)[5:]
    fields = dict(part.split("=", 1) for part in head.split() if "=" in part)
    step = fields.get("step")
    try:
        guid, entry = int(fields["guid"]), int(fields["id"])
        copper = int(fields.get("copper") or 0)
    except (KeyError, ValueError):
        return None
    if step not in STEPS:
        return None
    by = fields.get("by")
    try:
        quality = int(fields["q"]) if "q" in fields else None
    except ValueError:
        quality = None
    return {"step": step, "guid": guid, "id": entry, "copper": copper, "by": None if by in (None, "", "-") else by,
            "q": quality, "name": name.strip()}


class ItemTrail:
    """The item lines of events.jsonl (and events.jsonl.1 after a turn), read on from where the last reading stopped,
    each item's trail kept in `store`: {guid: {"id", "bot", "looted": at, "step", "at", "copper", "by"}}."""

    def __init__(self, store):
        self.store = store
        try:
            with open(store, encoding="utf-8") as handle:
                saved = json.load(handle)
            self.at, self.since = saved.get("at"), saved.get("since")
            self.items = {int(k): v for k, v in (saved.get("items") or {}).items()}
        except (OSError, ValueError, TypeError, AttributeError):
            self.at, self.since, self.items = None, None, {}

    def _lines(self, path, start, first=False):
        """The whole lines of `path` from `start`, and where the next reading starts; ([], start) without the file."""
        try:
            with open(path, "rb") as handle:
                size = handle.seek(0, os.SEEK_END)
                if first:
                    start = max(0, size - FIRST_SPAN)
                start = start if start <= size else 0
                handle.seek(start)
                data = handle.read(size - start)
        except OSError:
            return [], start
        if first and start:
            cut = data.find(b"\n") + 1
            data, start = data[cut:], start + cut
        end = data.rfind(b"\n") + 1     # a line still being written waits for the next reading
        return data[:end].decode("utf-8", errors="replace").splitlines(), start + end

    def read(self, folder, now=None):
        """Read what the module wrote since the last reading. Returns self.items."""
        path = os.path.join(folder, "events.jsonl")
        try:
            size = os.path.getsize(path)
        except OSError:
            return self.items
        lines = []
        if self.at is None:     # first reading: what both files still hold, the older first
            lines += self._lines(path + ".1", 0, first=True)[0]
            more, self.at = self._lines(path, 0, first=True)
            lines += more
        else:
            if size < self.at:  # the file turned over: the end of the old one, now .1, then the new one from its start
                lines += self._lines(path + ".1", self.at)[0]
                self.at = 0
            more, self.at = self._lines(path, self.at)
            lines += more
        changed = False
        for line in lines:
            if '"item"' not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict) or event.get("kind") != "item":
                continue
            step = parse(event.get("text"))
            if not step:
                continue
            at = int(event.get("at") or 0)
            self.since = min(self.since or at, at)
            item = self.items.setdefault(step["guid"], {"id": step["id"], "bot": event.get("bot") or ""})
            if step["q"] is not None:
                item["q"] = step["q"]
            if step["step"] == "looted":
                item["looted"] = at
                item["bot"] = event.get("bot") or item["bot"]
            if at >= int(item.get("at") or 0):
                item.update(step=step["step"], at=at, copper=step["copper"], by=step["by"])
            changed = True
        if changed or lines:
            self._prune(now)
            self._save()
        return self.items

    def _prune(self, now=None):
        old = (now or time.time()) - KEEP_DAYS * 86400
        self.items = {g: i for g, i in self.items.items() if int(i.get("at") or 0) >= old}
        if len(self.items) > KEEP_MOST:
            newest = sorted(self.items.items(), key=lambda kv: int(kv[1].get("at") or 0), reverse=True)[:KEEP_MOST]
            self.items = dict(newest)

    def _save(self):
        try:
            tmp = self.store + ".tmp"
            with open(tmp, "w", encoding="utf-8") as handle:
                json.dump({"at": self.at, "since": self.since, "items": self.items}, handle, separators=(",", ":"))
            os.replace(tmp, self.store)
        except OSError:
            pass


def lowest(items):
    """The lowest quality the module follows, as far as its lines tell (q=): 3 once a rare was seen, else 4 (epics,
    the module's first default)."""
    return min([int(i["q"]) for i in items.values() if i.get("q") is not None] + [4])


def summary(items, quality=None):
    """What became of the items followed (the trails kept, KEEP_DAYS): {quality: {last step: {"n", "copper"}}}.
    `quality`: entry -> item_template.Quality, for the trails without q=. copper: the gold received for "sold" and
    "vendor", the asking prices for "listed" and "expired". A trail whose quality is not known is left out."""
    out = {}
    for item in items.values():
        q = item.get("q")
        if q is None and quality:
            q = quality.get(int(item.get("id") or 0))
        if q is None or not item.get("step"):
            continue
        cell = out.setdefault(str(int(q)), {}).setdefault(item["step"], {"n": 0, "copper": 0})
        cell["n"] += 1
        cell["copper"] += int(item.get("copper") or 0)
    return out


def fates(rows, items, since, bonding=None):
    """{index of a row of `rows` (BotLoot.log finds, newest first): its badge}. A find takes the trail whose "looted"
    step has the same bot and item and is the closest in time (MATCH_S at most), each trail once. A find with no trail
    is "unknown" only when the module was already following items at that time and the item is of a quality it follows
    (lowest(): epics, or rares too since q=3 lines) and bound when equipped (`bonding`: entry -> item_template.bonding): the item left the paths the module follows. Any other
    find gets no badge (a bound item, a rare the module does not follow, a module before 3.4)."""
    by_key = {}
    for guid, item in items.items():
        if item.get("looted"):
            by_key.setdefault((item.get("bot"), int(item["id"])), []).append((int(item["looted"]), guid))
    used, out, least = set(), {}, lowest(items)
    for index, row in enumerate(rows):
        candidates = by_key.get((row.get("bot"), int(row.get("itemId") or 0)), [])
        best = min(((abs(at - int(row.get("ts") or 0)), guid) for at, guid in candidates if guid not in used),
                   default=None)
        if best and best[0] <= MATCH_S:
            used.add(best[1])
            item = items[best[1]]
            out[index] = {"step": item["step"], "at": item["at"], "copper": item.get("copper") or 0, "by": item.get("by")}
        elif since and int(row.get("ts") or 0) >= since and int(row.get("quality") or 0) >= least \
                and bonding and bonding.get(int(row.get("itemId") or 0)) == BOE:
            out[index] = {"step": "unknown"}
    return out

"""IA Legends (CoA Bots 3.4.1): the legends the CoA Mind bots know, praised when a player names one.

Two sources, so that an update never undoes what the player did:
- the SHIPPED list comes with the package and is replaced by each update;
- the PLAYER layer, written by this page only: an entry per legend the player added, edited or deleted. A deleted
  legend stays there as a tombstone, so an update that ships it again does not bring it back.
The merge: the player's entry wins; a shipped legend the player never touched is shown as shipped; a legend shipped
by an update is simply added. Restore removes the player's entry, so the shipped text shows again.

Each legend: key (stable, a-z 0-9 _ -), name, aliases, text. It is player text that ends up in a prompt and in HTML:
clean() bounds it and strips the control characters; the page escapes it.
The storage format (where the two sources live) is set by the module; STORE below is the one place that knows it.
"""
import json
import os
import re
import shutil
import time
import unicodedata

NAME_MAX, ALIAS_MAX, ALIASES_MAX, TEXT_MAX = 24, 24, 5, 300
STATES = ("shipped", "edited", "deleted", "added")
KEY_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,47}$")

# Where the two sources live, relative to the realm's config folder (to align with the module's format).
STORE = {"shipped": "coamind-legends.json", "player": "coamind-legends.player.json"}


def _line(value, limit):
    """One line of text: no control characters (newlines included), spaces folded, at most `limit` characters."""
    text = "".join(" " if unicodedata.category(c).startswith("C") else c for c in str(value or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text, len(text) > limit


def make_key(name, taken=()):
    """A stable key from a name: ASCII lower case, accents dropped; -2, -3… when it is taken."""
    base = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    base = re.sub(r"[^a-z0-9]+", "-", base).strip("-")[:40] or "legend"
    key, n = base, 2
    while key in taken:
        key, n = "%s-%d" % (base, n), n + 1
    return key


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
        if alias and alias.lower() not in seen:
            seen.add(alias.lower())
            aliases.append(alias)
    if len(aliases) > ALIASES_MAX:
        errors["aliases"] = "At most %d aliases." % ALIASES_MAX
    text, long_text = _line(entry.get("text"), TEXT_MAX)
    if not text:
        errors["text"] = "A few sentences are needed."
    elif long_text:
        errors["text"] = "At most %d characters." % TEXT_MAX
    return {"name": name, "aliases": aliases, "text": text}, errors


def _read(path):
    try:
        with open(path, encoding="utf-8-sig") as handle:
            doc = json.load(handle)
    except FileNotFoundError:
        return None
    return doc


def read_shipped(path):
    """The shipped list: {key: legend}; a legend without a valid key or name is skipped."""
    doc = _read(path)
    items = doc.get("legends") if isinstance(doc, dict) else doc
    out = {}
    for item in items if isinstance(items, list) else []:
        if isinstance(item, dict) and KEY_RE.match(str(item.get("key") or "")):
            legend, errors = clean(item)
            if "name" not in errors:
                out[item["key"]] = legend
    return out


def read_player(path):
    """The player layer: {key: {"state", "at", and name/aliases/text unless deleted}}."""
    doc = _read(path)
    items = doc.get("legends") if isinstance(doc, dict) else None
    out = {}
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict) or not KEY_RE.match(str(item.get("key") or "")) \
                or item.get("state") not in ("edited", "deleted", "added"):
            continue
        entry = {"state": item["state"], "at": int(item.get("at") or 0)}
        if item["state"] != "deleted":
            legend, errors = clean(item)
            if errors:
                continue
            entry.update(legend)
        out[item["key"]] = entry
    return out


def merge(shipped, player):
    """The list the page shows, sorted by name: key, name, aliases, text, state, at, and shipped (the shipped text,
    for a legend the player edited or deleted, so Restore can show what it brings back)."""
    rows = []
    for key in set(shipped) | set(player):
        mine, base = player.get(key), shipped.get(key)
        if mine is None:
            rows.append(dict(base, key=key, state="shipped", at=0))
            continue
        if mine["state"] == "deleted":
            row = dict(base or {"name": key, "aliases": [], "text": ""}, key=key, state="deleted", at=mine["at"])
        else:
            # an "added" legend that an update now ships under the same key stays the player's: shown as edited
            state = "edited" if base is not None else "added"
            row = dict({k: mine[k] for k in ("name", "aliases", "text")}, key=key, state=state, at=mine["at"])
        if base is not None:
            row["shipped"] = base
        rows.append(row)
    return sorted(rows, key=lambda r: (r["name"].lower(), r["key"]))


class Legends:
    """The two sources of one realm (its config folder), and the writes of the page."""

    def __init__(self, folder, backups=None):
        self.shipped_path = os.path.join(folder, STORE["shipped"])
        self.player_path = os.path.join(folder, STORE["player"])
        self.backups = backups

    def payload(self):
        shipped, player = read_shipped(self.shipped_path), read_player(self.player_path)
        return {"rows": merge(shipped, player), "shipped": os.path.exists(self.shipped_path),
                "limits": {"name": NAME_MAX, "alias": ALIAS_MAX, "aliases": ALIASES_MAX, "text": TEXT_MAX}}

    def change(self, action, body, now=None):
        """add / edit / delete / restore. Returns (payload, errors); errors stops the write."""
        now = int(now or time.time())
        body = body if isinstance(body, dict) else {}
        shipped, player = read_shipped(self.shipped_path), read_player(self.player_path)
        key = str(body.get("key") or "")
        if action == "add":
            legend, errors = clean(body)
            if errors:
                return None, errors
            key = make_key(legend["name"], set(shipped) | set(player))
            player[key] = dict(legend, state="added", at=now)
        elif action in ("edit", "delete", "restore"):
            if key not in shipped and key not in player:
                return None, {"key": "No such legend."}
            if action == "edit":
                legend, errors = clean(body)
                if errors:
                    return None, errors
                if key in shipped and legend == shipped[key]:
                    player.pop(key, None)          # edited back to the shipped text: nothing of the player's left
                else:
                    player[key] = dict(legend, state="added" if key not in shipped else "edited", at=now)
            elif action == "delete":
                if key in shipped:
                    player[key] = {"state": "deleted", "at": now}   # the tombstone: an update will not bring it back
                else:
                    player.pop(key, None)          # the player's own legend: nothing shipped to keep out
            else:
                if key not in shipped:
                    return None, {"key": "Nothing shipped to restore."}
                player.pop(key, None)
        else:
            return None, {"action": "unknown action"}
        self._write(player)
        return self.payload(), None

    def _write(self, player):
        if self.backups and os.path.exists(self.player_path):
            os.makedirs(self.backups, exist_ok=True)
            shutil.copy2(self.player_path, os.path.join(
                self.backups, STORE["player"] + "." + time.strftime("%Y%m%d-%H%M%S")))
        items = [dict({"key": key}, **entry) for key, entry in sorted(player.items())]
        temp = self.player_path + ".tmp"
        with open(temp, "w", encoding="utf-8", newline="\n") as handle:
            json.dump({"version": 1, "legends": items}, handle, ensure_ascii=False, indent=1)
            handle.write("\n")
        os.replace(temp, self.player_path)

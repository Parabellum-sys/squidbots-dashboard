"""The health of each realm, once a minute, at almost no cost to the servers.

What one round reads, per realm: is its worldserver process alive and its world port open, the process's memory and
processor time (Windows, directly: webapp/procinfo.py), and, when the world is up, one `server info` on its remote
console (players, characters in world, update diff: the "tick"). It never asks MySQL: the database is read only when a
page asks for figures. The bots online come from bot-status.json, which the server writes anyway.

Kept: one point a minute for the last 24 hours, one point every 10 minutes (averaged) for the last 7 days, and the
realm's events (started, stopped, crash report written) for the last 7 days, saved in the realm's data folder.
"""
import glob
import json
import os
import socket
import threading
import time

from . import procinfo, ra

DAY, WEEK = 24 * 3600, 7 * 24 * 3600
SAVE_EVERY = 300


def port_open(port):
    if not port:
        return False
    try:
        with socket.create_connection(("127.0.0.1", int(port)), timeout=0.6):
            return True
    except OSError:
        return False


def _read(path, empty):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return empty


class Track:
    """What the monitor keeps for one realm."""

    def __init__(self, path):
        self.path = path
        saved = _read(path, {})
        self.minutes = saved.get("minutes") or []
        self.tens = saved.get("tens") or []
        self.events = saved.get("events") or []
        self.state = {"running": False}
        self.pending = []          # minute points not yet folded into a 10-minute point
        self.crash_seen = saved.get("crashSeen") or time.time()
        self.saved = 0.0

    def add(self, point):
        now = point["ts"]
        self.minutes = [p for p in self.minutes if now - p["ts"] <= DAY] + [point]
        self.pending.append(point)
        if now - self.pending[0]["ts"] >= 540:
            self.tens = [p for p in self.tens if now - p["ts"] <= WEEK] + [fold(self.pending)]
            self.pending = []

    def event(self, kind, text=""):
        now = time.time()
        self.events = [e for e in self.events if now - e["ts"] <= WEEK][-199:] + [{"ts": round(now), "kind": kind, "text": text}]

    def save(self, force=False):
        if not force and time.time() - self.saved < SAVE_EVERY:
            return
        self.saved = time.time()
        body = json.dumps({"minutes": self.minutes, "tens": self.tens, "events": self.events,
                           "crashSeen": self.crash_seen}, separators=(",", ":"))
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path + ".tmp", "w", encoding="utf-8") as handle:
                handle.write(body)
            os.replace(self.path + ".tmp", self.path)
        except OSError:
            pass


def fold(points):
    """Ten minute points as one: the mean of each figure (the maximum of the tick and of the memory too)."""
    out = {"ts": points[-1]["ts"], "up": round(sum(1 for p in points if p.get("up")) / len(points), 2)}
    for key in ("ram", "cpu", "tick", "players", "bots"):
        values = [p[key] for p in points if p.get(key) is not None]
        if values:
            out[key] = round(sum(values) / len(values), 1)
    for key in ("tick", "ram"):
        values = [p[key] for p in points if p.get(key) is not None]
        if values:
            out[key + "Max"] = max(values)
    return out


class Monitor:
    """`realms`: the Realm list; `root`: the repack (for the RA account); `bots_online(key)`: the bots in the
    realm's live snapshot, or None. `every` seconds between rounds; 0 turns sampling off (state is then read
    on demand, without history)."""

    def __init__(self, realms, root, bots_online, every=60, coa_exe=None, use_ra=True, live=None, refresh=None):
        self.realms = realms
        self.root = root
        self.bots_online = bots_online
        self.every = every
        self.coa_exe = os.path.normpath(coa_exe) if coa_exe else ""
        self.use_ra = use_ra
        self.live = live        # realm key -> {"tick", "players"} from SquidBot's world.json, when the console gives none
        self.refresh = refresh  # called before each round: finds the realms the launcher created since the start
        self.lock = threading.Lock()
        self.cpu = procinfo.CpuMeter()
        self.tracks = {r.key: Track(r.file("perf.json")) for r in realms}
        self._coa_ra = None

    # ---- the worldserver of each realm
    def _pid(self, realm, others):
        """The realm's worldserver pid: the one the launcher or manage.py recorded, when it is still a worldserver;
        for the CoA realm without a record, the worldserver of this repack that no other realm claims."""
        pid = realm.pid()
        if pid and procinfo.path_of(pid).lower().endswith("worldserver.exe") and (realm.key != "coa" or pid not in others):
            return pid
        # No record (a world started by hand or by a script): the worldserver listening on the realm's world port.
        if realm.world_port:
            pid = procinfo.listeners().get(realm.world_port, 0)
            if pid and pid not in others and procinfo.path_of(pid).lower().endswith("worldserver.exe"):
                return pid
        if realm.key != "coa":
            return 0
        # Every realm runs the same worldserver.exe: the CoA realm never takes a world another realm recorded, or one
        # listening on another realm's port (a realm the dashboard does not know yet, say).
        running = procinfo.find("worldserver.exe")
        if self.coa_exe:
            for candidate, path in running.items():
                if candidate not in others and os.path.normcase(os.path.normpath(path)) == os.path.normcase(self.coa_exe):
                    return candidate
            return 0
        root = os.path.normcase(os.path.abspath(self.root or "")) + os.sep
        for candidate, path in running.items():
            if candidate not in others and os.path.normcase(path).startswith(root):
                return candidate
        return 0

    def _ra_port(self, realm):
        """The realm's console port. A launcher realm without one has none: never the CoA realm's, or a command meant
        for it would run on the CoA world."""
        if realm.ra_port or realm.key != "coa":
            return realm.ra_port
        if self._coa_ra is None:
            self._coa_ra = ra.account(self.root)[2]
        return self._coa_ra

    def look(self, realm, others=(), with_ra=True):
        """The realm's state right now."""
        pid = self._pid(realm, others)
        listening = port_open(realm.world_port) if realm.world_port else None
        running = bool(pid) if listening is None else listening
        state = {"running": running, "starting": bool(pid) and listening is False, "pid": pid or None,
                 "ramMo": None, "cpu": None, "disabled": realm.disabled, "at": round(time.time())}
        if pid:
            sample = self.cpu.sample(pid)
            if sample:
                state["ramMo"], state["cpu"] = sample["ramMo"], sample["cpu"]
        if running and with_ra and self.use_ra:
            try:
                state.update(ra.parse_info(ra.command(self.root, self._ra_port(realm), "server info", timeout=6)))
                state["ra"] = True
            except ra.RaError as error:
                state["ra"], state["raError"] = False, str(error)
        if running and self.live and state.get("tick") is None and state.get("tickMean") is None:
            try:
                figures = self.live(realm.key) or {}
            except Exception:  # noqa: BLE001  a comfort: the tile stays "–"
                figures = {}
            if figures.get("tick") is not None:
                state["tickMean"], state["tickSource"] = figures["tick"], "squidbot"
            if state.get("players") is None and figures.get("players") is not None:
                state["players"] = figures["players"]
        state["bots"] = self.bots_online(realm.key) if running else None
        return state

    def _claimed(self):
        """The worlds of the other realms, which the CoA realm never takes: the pids the launcher recorded for them,
        and whatever listens on one of their world ports, those of every Royaumes/<key>/realm.json included."""
        pids = {realm.pid() for realm in self.realms if realm.key != "coa"}
        ports = {realm.world_port for realm in self.realms if realm.key != "coa"}
        # A bound instance (a showcase) took one launcher realm's record for itself (Malfurion: Royaumes/living):
        # that world is its own, never another realm's.
        coa = self.realms[0] if self.realms else None
        own = os.path.normcase(os.path.abspath(coa.pid_file)) if coa is not None and coa.pid_file else ""
        for name in glob.glob(os.path.join(glob.escape(self.root or ""), "Royaumes", "*", "realm.json")):
            saved = _read(name, {})
            if not isinstance(saved, dict):
                continue
            if own and os.path.normcase(os.path.abspath(os.path.join(os.path.dirname(name), ".state.json"))) == own:
                continue
            try:
                ports.add(int(saved.get("worldPort") or 0))
            except (TypeError, ValueError):
                pass
            record = _read(os.path.join(os.path.dirname(name), ".state.json"), {})
            try:
                pids.add(int((record if isinstance(record, dict) else {}).get("pid") or 0))
            except (TypeError, ValueError):
                pass
        coa_port = self.realms[0].world_port if self.realms else 0
        ports -= {0, coa_port}
        if ports:
            pids |= {pid for port, pid in procinfo.listeners().items() if port in ports}
        return pids - {0}

    def add_realm(self, realm):
        """A realm the launcher created while the dashboard runs: its curves and events from now on."""
        with self.lock:
            self.tracks.setdefault(realm.key, Track(realm.file("perf.json")))

    def round(self):
        if self.refresh:
            try:
                self.refresh()
            except Exception as error:  # noqa: BLE001  the known realms are still watched
                print("Realm discovery failed:", error, flush=True)
        pids = self._claimed()
        changed = set()
        for realm in self.realms:
            track = self.tracks[realm.key]
            before = track.state
            try:
                state = self.look(realm, pids)
            except Exception as error:  # noqa: BLE001  one realm's trouble never stops the others
                state = {"running": False, "error": str(error), "at": round(time.time())}
            if before.get("running") and state.get("running") and before.get("pid") and state.get("pid") \
                    and before["pid"] != state["pid"]:
                # Stopped and started again between two rounds (a new exe put in place, say): both events.
                track.event("stop", "restart")
                track.event("start", "restart")
                changed.add(realm.key)
            elif before.get("running") != state.get("running") and "at" in before:
                # The launcher forgets a realm's pid (.state.json) when it stops it: a world gone while its pid is
                # still recorded stopped on its own, a crash even when the core wrote no report (a heap fault, say).
                gone = (not state.get("running") and realm.key != "coa" and before.get("pid")
                        and realm.pid() == before.get("pid"))
                track.event("start" if state.get("running") else "down" if gone else "stop")
                changed.add(realm.key)
            with self.lock:
                track.state = state
                track.add({"ts": state["at"], "up": 1 if state.get("running") else 0, "ram": state.get("ramMo"),
                           "cpu": state.get("cpu"), "tick": state.get("tickMean") or state.get("tick"),
                           "players": state.get("players"), "bots": state.get("bots")})
        changed |= self._crash_reports()
        for realm in self.realms:
            self.tracks[realm.key].save(force=realm.key in changed)     # events at once, curves every few minutes

    def _crash_reports(self):
        """New crash reports, each given to its realm. Every realm runs the same worldserver.exe, which writes its
        reports beside itself (CoA-Bots/Core/Crashes): a report belongs to the realm whose world went down
        within the three minutes after it, else to the CoA realm. Returns the realms that got one."""
        coa = self.tracks[self.realms[0].key]
        folders = {folder for realm in self.realms for folder in realm.crashes}
        found = sorted((os.path.getmtime(f), f) for folder in folders
                       for f in glob.glob(os.path.join(glob.escape(folder), "*.txt")))
        new = [(t, f) for t, f in found if t > coa.crash_seen]
        if not new:
            return set()
        coa.crash_seen = new[-1][0]
        got = set()
        for stamp, name in new:
            owner, event = self.realms[0].key, None
            for realm in self.realms[1:]:
                for e in self.tracks[realm.key].events:
                    if e["kind"] == "down" and stamp - 5 <= e["ts"] <= stamp + 180:
                        owner, event = realm.key, e
            when = time.strftime("%d/%m %H:%M", time.localtime(stamp))
            if event is not None:
                event["text"] = when + " · " + os.path.basename(name)     # the down event gets its report
            else:
                self.tracks[owner].event("crash", when + " · " + os.path.basename(name))
            got.add(owner)
        return got

    def crashes(self, key, since):
        """When the realm crashed since `since`: its crash reports and its worlds gone down on their own."""
        track = self.tracks.get(key)
        with self.lock:
            return [e["ts"] for e in (track.events if track else [])
                    if e["kind"] in ("crash", "down") and e["ts"] > since]

    def loop(self):
        while True:
            started = time.time()
            try:
                self.round()
            except Exception as error:  # noqa: BLE001
                print("Monitor round failed:", error, flush=True)
            time.sleep(max(5, self.every - (time.time() - started)))

    def start(self):
        if self.every:
            threading.Thread(target=self.loop, daemon=True).start()

    def stop(self):
        for track in self.tracks.values():
            track.save(force=True)

    # ---- what the pages read
    def state(self, key):
        """The realm's last known state. Without sampling, it is read now (without the console)."""
        track = self.tracks.get(key)
        if track is None:
            return {"running": False}
        if not self.every or "at" not in track.state or time.time() - track.state["at"] > max(180, 3 * self.every):
            realm = next(r for r in self.realms if r.key == key)
            with self.lock:
                track.state = self.look(realm, self._claimed(), with_ra=False)
        return track.state

    def series(self, key, span="day"):
        track = self.tracks.get(key)
        if track is None:
            return {}
        with self.lock:
            return {"points": list(track.minutes if span == "day" else track.tens),
                    "events": list(track.events[-60:]), "state": dict(track.state), "every": self.every}

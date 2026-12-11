"""One shared world for every browser: the public view and the admin console."""
import threading
import time
import streamlit as st
from network import (TYPES, HQ, new_nodes, new_flood, build_network, why_down,
                     cut_off, in_range, CENTER_LAT, CENTER_LON)
from sim import step, find_path, new_message

PRIORITY = {1: "SOS", 2: "Medical", 3: "Routine"}
LOW = 25        # battery % that counts as low


class World:
    def __init__(self):
        self.lock = threading.RLock()
        self.reset()

    def reset(self):
        with self.lock:
            self.nodes, self.cut, self.flood = new_nodes(), set(), new_flood()
            self.messages, self.events, self.history = [], [], []
            self.tick, self.run = 0, time.time()
            self.auto, self.dice = False, False
            self.storm, self.storm_loss = False, 0.1   # clear weather at first

    @property
    def weather(self):
        """None in clear weather, otherwise the extra packet loss the storm adds."""
        return self.storm_loss if self.storm else None

    def event(self, simple, detail="", repeat=False):
        self.events.insert(0, {"step": self.tick, "simple": simple,
                               "detail": detail, "repeat": repeat})

    def label(self, m):
        return f"Message {m['id']} ({PRIORITY[m['priority']]})"

    def graph(self):
        return build_network(self.nodes, self.cut, self.flood, self.weather)

    def send(self, source, target, priority, text=""):
        with self.lock:
            m = new_message(len(self.messages) + 1, source, target, priority, text)
            self.messages.append(m)
            self.event(f"**{self.label(m)}** created at {source}, going to {target}.")
            return m["id"]

    def run_step(self):
        """Advance one step and record what happened to each message."""
        with self.lock:
            active = [m for m in self.messages if m["status"] != "delivered"]
            if not active:
                return
            self.tick += 1
            before = {m["id"]: m["simple"] for m in active}
            power = {k: n["battery"] for k, n in self.nodes.items()}
            step(self.nodes, self.messages, self.cut, self.flood, self.weather, self.dice)
            for m in sorted(active, key=lambda m: (m["priority"], m["id"]), reverse=True):
                self.event(f"**{self.label(m)}**: {m['simple']}", m["reason"],
                           repeat=m["simple"] == before[m["id"]])
            for k, n in self.nodes.items():
                was = power.get(k)
                if was is None or not TYPES[n["type"]]["drain"]:
                    continue
                if n["battery"] <= 0 < was:
                    self.event(f"**{k}** battery is empty.")
                elif n["battery"] < LOW <= was:
                    self.event(f"**{k}** battery is low ({n['battery']}%).")
            words = {"in transit": "Moved to", "queued": "Saved at", "waiting": "Waiting at",
                     "retrying": "Retrying at", "delivered": "Delivered to"}
            row = {"Step": self.tick}
            for m in self.messages:
                row[self.label(m)] = f"{words[m['status']]} {m['at']}"
            self.history.append(row)

    def act(self, a):
        """Apply what the admin did on the map."""
        with self.lock:
            if a["kind"] == "move":
                self.nodes[a["name"]].update(lat=a["lat"], lon=a["lon"])
                self.event(f"Admin moved {a['name']}.")
            elif a["kind"] == "node":
                node = self.nodes[a["name"]]
                node["off"] = not node["off"]
                self.event(f"Admin switched {'off' if node['off'] else 'on'} {a['name']}.")
            elif a["kind"] == "link":
                pair = tuple(sorted((a["a"], a["b"])))
                self.cut ^= {pair}
                self.event(f"Admin {'cut' if pair in self.cut else 'repaired'} the link "
                           f"from {a['a']} to {a['b']}.")

    def route_ahead(self, G, m):
        """Where the message would go next, or None if there is no path."""
        if m["status"] == "delivered":
            return []
        path = find_path(G, self.nodes, m["at"], m["to"])
        return path[1:] if path else None

    def picture(self, G, only=None, editable=False):
        """Everything the map needs to draw. only = message ids to show."""
        msgs = [m for m in self.messages if only is None or m["id"] in only]
        isolated = cut_off(G)
        nodes = []
        for name, n in self.nodes.items():
            held = [m for m in msgs if m["at"] == name]
            mains = TYPES[n["type"]]["drain"] == 0
            nodes.append({
                "name": name, "type": n["type"], "lat": n["lat"], "lon": n["lon"],
                "range": TYPES[n["type"]]["range"], "height": n["height"],
                "down": why_down(name, self.nodes, self.flood),
                "isolated": name in isolated,
                "battery": None if mains else n["battery"],
                "messages": [{"id": m["id"], "colour":
                              "#188038" if m["status"] == "delivered" else
                              "#d93025" if m["priority"] == 1 else "#1a73e8"}
                             for m in held]})
        travelled, planned, hops = set(), set(), []
        for m in msgs:
            travelled |= {frozenset(e) for e in zip(m["trail"], m["trail"][1:])}
            ahead = self.route_ahead(G, m)
            route = [m["at"]] + ahead if ahead else []
            planned |= {frozenset(e) for e in zip(route, route[1:])}
            if len(m["trail"]) > 1:
                hops.append({"key": f"{self.run}-{m['id']}-{len(m['trail'])}",
                             "a": m["trail"][-2], "b": m["trail"][-1], "priority": m["priority"]})
        links, names = [], list(self.nodes)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if in_range(self.nodes[a], self.nodes[b]) > 1:
                    continue
                pair, e = frozenset((a, b)), {}
                if tuple(sorted((a, b))) in self.cut:
                    kind, info = "cut", "Cut by admin"
                elif not G.has_edge(a, b):
                    kind, info = "off", "One end is down"
                else:
                    e = G[a][b]
                    info = (f"{e['rssi']} dBm ({e['quality']} signal)<br>{e['loss']:.0%} loss, "
                            f"{e['latency']} ms, {e['bandwidth']} msg/step")
                    kind = ("planned" if pair in planned else
                            "travelled" if pair in travelled else "ok")
                links.append({"a": a, "b": b, "state": kind, "info": info,
                              "rssi": e.get("rssi"), "quality": e.get("quality")})
        return {"nodes": nodes, "links": links, "flood": self.flood, "hops": hops,
                "center": [CENTER_LAT, CENTER_LON], "editable": editable,
                "storm": self.storm}


@st.cache_resource
def get_world():
    """Created once per server, so everyone sees the same network."""
    world = World()

    def ticker():                      # Auto run keeps going with no page open
        while True:
            time.sleep(1.5)
            try:
                if world.auto:
                    world.run_step()
            except Exception:
                pass
    threading.Thread(target=ticker, daemon=True).start()
    return world

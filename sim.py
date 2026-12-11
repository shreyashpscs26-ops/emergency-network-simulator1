"""Person 3: routing and message movement, one hop per step."""
import random
import networkx as nx
from network import TYPES, build_network, why_down


def find_path(G, nodes, start, end):
    """Dijkstra. Prefers fast, reliable links and relays with battery left."""
    def cost(a, b, link):
        expected = link["latency"] / (1 - link["loss"])    # includes resends
        tired = 0
        if TYPES[nodes[b]["type"]]["drain"] and b != end:
            tired = (100 - nodes[b]["battery"]) / 100
        return expected * (1 + tired)

    try:
        return nx.shortest_path(G, start, end, weight=cost)
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return None


def what_broke(old_path, G, nodes, cut_links, flood):
    """List, in plain words, what stops us using an earlier route."""
    words = {"switched off": "is switched off", "flooded": "is flooded",
             "battery empty": "has an empty battery"}
    problems = []
    for name in old_path:
        reason = why_down(name, nodes, flood)
        if reason:
            problems.append(f"{name} {words[reason]}")
    for a, b in zip(old_path, old_path[1:]):
        if a in G and b in G and not G.has_edge(a, b):
            if tuple(sorted((a, b))) in cut_links:
                problems.append(f"the link from {a} to {b} is cut")
            else:
                problems.append(f"{a} and {b} are out of range")
    return problems


def describe(G, path):
    links = [G[a][b] for a, b in zip(path, path[1:])]
    total = sum(link["latency"] for link in links)
    weakest = min(link["rssi"] for link in links)
    return f"{' > '.join(path)} ({total} ms, weakest link {weakest} dBm)"


def note(m, status, simple, detail):
    """simple = for everyone, detail = for people who want the numbers."""
    m["status"], m["simple"], m["reason"] = status, simple, detail
    m["log"].append((simple, detail))


def new_message(number, source, target, priority, text=""):
    return {"id": number, "from": source, "to": target, "at": source,
            "priority": priority, "text": text, "status": "new", "reason": "Not sent yet",
            "simple": "", "steps": 0, "ms": 0, "plan": [], "trail": [source],
            "progress": 0.0, "link": None,
            "log": []}


def step(nodes, messages, cut_links, flood, storm_loss, random_loss=False):
    used = {}   # transmissions on each link during this step

    # SOS (1) first, then medical (2), then normal (3). Oldest first.
    for m in sorted(messages, key=lambda m: (m["priority"], m["id"])):
        if m["status"] == "delivered":
            continue
        m["steps"] += 1

        # rebuilt each time, because a battery may have just run out
        G = build_network(nodes, cut_links, flood, storm_loss)
        here = m["at"]
        path = find_path(G, nodes, here, m["to"])

        # compare with the last plan, or with a world where nothing is broken
        old = m["plan"]
        if not old:
            healthy = {name: {**n, "off": False, "battery": max(n["battery"], 1)}
                       for name, n in nodes.items()}
            intact = build_network(healthy, storm_loss=storm_loss)
            old = find_path(intact, nodes, here, m["to"]) or []
        problems = what_broke(old, G, nodes, cut_links, flood)
        because = f" because {' and '.join(problems)}" if problems else ""

        if path is None:
            note(m, "queued",
                 f"Saved at {here}. No path to {m['to']} right now{because}.",
                 f"No route from {here} to {m['to']}{because}. Message stored.")
            continue

        nxt = path[1]
        link = G[here][nxt]
        key = frozenset((here, nxt))

        if used.get(key, 0) >= link["bandwidth"]:
            note(m, "waiting",
                 f"Waiting at {here}. The link to {nxt} is busy.",
                 f"Congestion: {here}-{nxt} carries {link['bandwidth']} message(s) "
                 "per step. Higher priority and older messages go first.")
            continue
        used[key] = used.get(key, 0) + 1

        # sending costs battery even if the packet gets lost
        drain = TYPES[nodes[here]["type"]]["drain"]
        nodes[here]["battery"] = max(0, nodes[here]["battery"] - drain)
        m["ms"] += link["latency"]

        # Default: a lossy link needs several steps (progress adds up by
        # 1 - loss each step, the hop completes at 100%). Optional: dice.
        if random_loss:
            lost = random.random() < link["loss"]
            how = f"random roll, loss chance {link['loss']:.0%}"
        else:
            if m["link"] != (here, nxt):
                m["link"], m["progress"] = (here, nxt), 0.0
            m["progress"] += 1 - link["loss"]
            lost = m["progress"] < 0.999
            how = f"hop progress {min(m['progress'], 1):.0%}, loss {link['loss']:.0%}"
            if not lost:
                m["progress"] = 0.0
        if lost:
            note(m, "retrying",
                 f"{link['quality'].capitalize()} signal from {here} to {nxt} "
                 f"({link['rssi']} dBm). Sending again.",
                 f"{here}-{nxt}: {link['rssi']} dBm ({link['quality']}), {how}.")
            continue

        simple = f"Moved from {here} to {nxt}."
        if not old or path == old:
            detail = f"Best route: {describe(G, path)}."
        elif problems:
            simple = f"Moved from {here} to {nxt}, taking another path{because}."
            detail = f"Rerouted: {describe(G, path)}{because}."
        else:
            detail = f"Switched to a better route: {describe(G, path)}."

        m["at"] = nxt
        m["trail"].append(nxt)
        m["plan"] = path[1:]
        if nxt == m["to"]:
            m["plan"] = []
            note(m, "delivered", f"Delivered to {nxt}.", detail)
        else:
            note(m, "in transit", simple, detail)

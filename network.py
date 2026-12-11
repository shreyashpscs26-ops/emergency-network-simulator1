"""Person 2: equipment, positions on the real map, radio links, flood."""
import math
import networkx as nx

# Change these two numbers to move the whole scenario to your own area.
CENTER_LAT, CENTER_LON = 10.1076, 76.3516     # Aluva, Kerala (Periyar river)

HQ = "Rescue HQ"

# range = radio reach in metres
# drain = battery % used per transmission (0 = mains or generator power)
# height = default mounting height in metres above the normal river level
TYPES = {
    "phone":  {"range": 850,  "drain": 3,  "height": 3.0},   # handheld radio / phone
    "relay":  {"range": 1150, "drain": 4,  "height": 5.0},   # solar or battery relay
    "tower":  {"range": 1650, "drain": 0,  "height": 9.0},
    "rescue": {"range": 1300, "drain": 0,  "height": 8.0},
}

# name: (type, metres east of centre, metres north of centre, battery %, mounting height m)
START = {
    "Riverside":      ("phone", -2000, 750, 100, 3.0),
    "School shelter": ("phone", -1950, -300, 100, 6.5),
    "Farm":           ("phone", -400, -1000, 100, 2.5),
    "Boat dock":      ("phone", -900, 1350, 100, 2.0),
    "Clinic":         ("phone", 1000, -600, 100, 3.5),
    "Hill village":   ("phone", 1100, 1250, 100, 9.5),
    "Relay 1":        ("relay", -1300, 900, 100, 4.0),
    "Relay 2":        ("relay", -1200, 0, 100, 6.0),
    "Relay 3":        ("relay", -300, 800, 30, 5.0),     # weak battery on purpose
    "Relay 4":        ("relay", -250, -250, 100, 7.0),
    "Relay 5":        ("relay", -800, 450, 100, 5.5),
    "Relay 6":        ("relay", 250, -700, 70, 4.5),
    "Relay 7":        ("relay", 1300, 650, 100, 7.5),
    "Cell tower":     ("tower", 700, 250, 100, 9.0),
    HQ:               ("rescue", 1900, 150, 100, 8.0),
}


def to_latlon(east, north):
    lat = CENTER_LAT + north / 111320
    lon = CENTER_LON + east / (111320 * math.cos(math.radians(CENTER_LAT)))
    return lat, lon


def metres(a, b):
    """Distance between two points (accurate enough for a few kilometres)."""
    north = (a["lat"] - b["lat"]) * 111320
    east = (a["lon"] - b["lon"]) * 111320 * math.cos(math.radians(CENTER_LAT))
    return math.hypot(north, east)


def new_node(kind, east, north, battery=100, height=None):
    lat, lon = to_latlon(east, north)
    return {"type": kind, "lat": lat, "lon": lon, "battery": battery, "off": False,
            "height": height or TYPES[kind]["height"]}


def new_nodes():
    return {name: new_node(*values) for name, values in START.items()}


MAX_WATER = 10.0   # top of the water gauge, metres above normal river level


def new_flood():
    return {"level": 0.0, "max": MAX_WATER}


def why_down(name, nodes, flood):
    """Return why a node is not working, or None if it is fine."""
    n = nodes[name]
    if n["off"]:
        return "switched off"
    if n["battery"] <= 0:
        return "battery empty"
    # water that reaches a unit's mounting height puts it out of action
    if flood["level"] > 0 and flood["level"] >= n["height"]:
        return "flooded"
    return None


def in_range(a, b):
    """Return distance / usable range. Above 1 means too far apart."""
    usable = min(TYPES[a["type"]]["range"], TYPES[b["type"]]["range"])
    return metres(a, b) / usable


# Signal strength in dBm (closer to 0 is stronger). The radios stop hearing
# each other at SENSITIVITY, which is where "distance = usable range".
SENSITIVITY, FAIR_ABOVE, GOOD_ABOVE = -90, -85, -75
CALM_BEST = -55      # strongest link in clear weather (radios side by side)
STORM_BEST = -76     # strongest link in a storm: already below "good"


def signal_dbm(ratio, stormy=False):
    """Clear weather: every link in range is good, -55 dBm up close to -75 dBm
    at the edge of range. Storm: every link is fair or weak, -76 dBm down to
    -90 dBm. Either way a longer link is weaker."""
    ratio = min(ratio, 1)
    if stormy:
        return STORM_BEST - (STORM_BEST - SENSITIVITY) * ratio
    return CALM_BEST - (CALM_BEST - GOOD_ABOVE) * ratio


def link_quality(ratio, storm_loss=None):
    """Signal strength decides everything else: no dice, no hidden numbers.
    storm_loss is None in clear weather, or the extra packet loss a storm adds.
    good (-75 dBm or better): no loss. fair (-75 to -85) and weak (below -85):
    loss grows as the margin above SENSITIVITY shrinks."""
    stormy = storm_loss is not None
    rssi = signal_dbm(ratio, stormy)
    margin = rssi - SENSITIVITY                                # 0 to 35 dB
    base = 0.5 * ((15 - margin) / 15) ** 2 if margin < 15 else 0.0
    return {
        "rssi": round(rssi),
        "quality": "good" if rssi >= GOOD_ABOVE else
                   "fair" if rssi >= FAIR_ABOVE else "weak",
        "latency": round(20 + 80 * ratio ** 2),              # milliseconds
        "loss": min(0.95, base + (storm_loss or 0.0)),        # 0 to 1
        "bandwidth": 3 if ratio < 0.5 else 2 if ratio < 0.8 else 1,
    }


def build_network(nodes, cut_links=(), flood=None, storm_loss=None):
    """Graph containing only the nodes and links that work right now.
    storm_loss: None for clear weather, or the extra loss a storm adds."""
    flood = flood or {"level": 0}
    G = nx.Graph()
    for name in nodes:
        if not why_down(name, nodes, flood):
            G.add_node(name)
    names = list(G.nodes)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ratio = in_range(nodes[a], nodes[b])
            if ratio <= 1 and tuple(sorted((a, b))) not in cut_links:
                G.add_edge(a, b, **link_quality(ratio, storm_loss))
    return G


def cut_off(G):
    """Working nodes that have no path to the rescue centre."""
    if HQ not in G:
        return list(G.nodes)
    connected = nx.node_connected_component(G, HQ)
    return [n for n in G if n not in connected]

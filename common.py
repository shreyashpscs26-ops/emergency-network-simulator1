"""Screen pieces shared by the public view and the admin console."""
import html
from collections import Counter
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from network import TYPES, HQ, cut_off, why_down
from world import LOW, PRIORITY

network_map = components.declare_component("network_map", path=str(Path(__file__).parent / "map"))
STYLE = ("<style>.block-container{padding-top:1.8rem;max-width:1500px}"
         "h1{font-size:1.6rem!important;font-weight:600;letter-spacing:-.01em;padding-bottom:0}"
         "h4{font-size:1rem!important;font-weight:600;color:#9fb0c3}"
         ".live{display:inline-block;width:8px;height:8px;border-radius:50%;background:#22c55e;margin-right:7px;animation:livepulse 1.8s ease-out infinite}"
         ".chips{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:0 0 14px}"
         ".chips .lbl{color:#8b98a9;font-size:13px;margin-left:6px}"
         ".chip{display:inline-flex;align-items:center;gap:7px;padding:3px 12px;border:1px solid #243040;"
         "border-radius:14px;background:#121821;font-size:13px;color:#cbd5e1}"
         ".chip i{width:8px;height:8px;border-radius:50%}"
         ".chip.zero{opacity:.45}"
         ".chip.storm{border-color:#b45309;background:#2a1d0a;color:#fcd34d}"
         "@keyframes livepulse{0%{box-shadow:0 0 0 0 rgba(34,197,94,.6)}100%{box-shadow:0 0 0 9px rgba(34,197,94,0)}}"
         "@keyframes glow{0%,100%{box-shadow:0 0 0 0 rgba(26,115,232,.55)}50%{box-shadow:0 0 0 5px rgba(26,115,232,0)}}"
         "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>")
LIVE = '<span class="live"></span>'


def journey(W, G, m):
    """A row of boxes: places visited, where it is now, places still to go."""
    def box(text, style):
        return (f"<span style='display:inline-block;padding:3px 10px;margin:2px;"
                f"border-radius:14px;font-size:13px;{style}'>{text}</span>")
    here = {"delivered": "#188038", "queued": "#b45309", "waiting": "#b45309",
            "retrying": "#b45309"}.get(m["status"], "#1a73e8")
    ahead = W.route_ahead(G, m)
    boxes = [box(n, "background:#14532d;color:#bbf7d0") for n in m["trail"][:-1]]
    boxes.append(box(f"<b>{m['at']}</b>", f"background:{here};color:white" +
                         ("" if m["status"] == "delivered" else ";animation:glow 2s ease-in-out infinite")))
    if ahead is None:
        boxes.append(box(f"no path to {m['to']}", "color:#f87171"))
    else:
        boxes += [box(n, "border:1px dashed #475569;color:#94a3b8") for n in ahead]
    headline = {"new": "Ready to send.", "delivered": f"Delivered in {m['steps']} steps.",
                "in transit": f"On the way. Now at {m['at']}."}.get(m["status"], m["simple"])
    problem = (f"<div style='color:#cbd5e1;margin:5px 0 7px;font-style:italic'>"
               f"\u201c{html.escape(m['text'])}\u201d</div>") if m.get("text") else "<br>"
    return (f"<div style='border:1px solid #243040;background:#121821;border-radius:8px;padding:10px 14px;"
            f"margin-bottom:8px'><b>{W.label(m)}</b> &nbsp; {headline}{problem}"
            f"{' &rarr; '.join(boxes)}</div>")


def conditions(W, G):
    """One line: the weather, and how many working links are good, fair or weak."""
    count = Counter(e["quality"] for *_, e in G.edges(data=True))
    weather = ('<span class="chip storm"><i style="background:#f59e0b"></i>Storm</span>' if W.storm else
               '<span class="chip"><i style="background:#38bdf8"></i>Clear weather</span>')
    signals = "".join(f'<span class="chip{"" if count[q] else " zero"}"><i style="background:{c}"></i>'
                      f'{count[q]} {q}</span>'
                      for q, c in (("good", "#22c55e"), ("fair", "#f59e0b"), ("weak", "#ef4444")))
    return f'<div class="chips">{weather}<span class="lbl">Signals</span>{signals}</div>'


def view(W, mine=None, admin=False):
    """The live screen. mine = message ids a visitor may see (None = all)."""
    G = W.graph()
    msgs = [m for m in W.messages if mine is None or m["id"] in mine]
    down = [k for k in W.nodes if why_down(k, W.nodes, W.flood)]
    isolated = cut_off(G)
    low = [k for k, n in W.nodes.items() if TYPES[n["type"]]["drain"] and n["battery"] < LOW]
    done = sum(m["status"] == "delivered" for m in msgs)

    st.markdown(conditions(W, G), unsafe_allow_html=True)
    stats = [("Delivered", f"{done} / {len(msgs)}"), ("Still on the way", len(msgs) - done),
             ("Equipment down", len(down)), ("Cut off from HQ", len(isolated)),
             ("Low battery", len(low))]
    if admin:
        steps = [m["steps"] for m in msgs if m["status"] == "delivered"]
        stats[1:1] = [("Delivery rate", f"{done / len(msgs):.0%}" if msgs else "-"),
                      ("Avg steps to deliver", f"{sum(steps) / len(steps):.1f}" if steps else "-")]
    for col, (title, value) in zip(st.columns(len(stats)), stats):
        col.metric(title, value, border=True)
    if HQ in down:
        st.error("Rescue HQ is offline.")
    elif isolated:
        st.warning("No route to Rescue HQ from: " + ", ".join(isolated))
    else:
        st.success("Every working location can reach Rescue HQ.")

    left, right = st.columns([2.2, 1])
    with left:
        network_map(data=W.picture(G, mine, admin), key="map", default=None,
                    on_change=(lambda: W.act(st.session_state.map)) if admin else None)
    with right:
        st.markdown("**What is happening**" if admin else "**Updates on your messages**")
        details = admin and st.toggle("Show technical details", key="details")
        with st.container(height=620):
            shown, empty = None, True
            for e in W.events:
                if mine is not None and not any(f"Message {i} (" in e["simple"] for i in mine):
                    continue
                if e["repeat"] and not details:
                    continue
                empty = False
                if e["step"] != shown:
                    shown = e["step"]
                    st.markdown(f"##### Step {shown}" if shown else "##### Start")
                st.markdown(e["simple"])
                if details and e["detail"]:
                    st.caption(e["detail"])
            if empty:
                st.markdown("Nothing yet. Send a message to begin.")

    if msgs:
        st.markdown("#### Where are the messages?" if admin else "#### Your messages")
        for m in msgs:
            st.markdown(journey(W, G, m), unsafe_allow_html=True)

    if admin and msgs:
        st.markdown("#### Delivery by priority")
        table = []
        for p, name in PRIORITY.items():
            group = [m for m in msgs if m["priority"] == p]
            got = [m for m in group if m["status"] == "delivered"]
            if group:
                table.append({"Priority": name, "Sent": len(group), "Delivered": len(got),
                              "Delivery rate": 100 * len(got) / len(group),
                              "Avg steps": round(sum(m["steps"] for m in got) / len(got), 1) if got else None,
                              "Avg radio time (ms)": round(sum(m["ms"] for m in got) / len(got)) if got else None})
        st.dataframe(table, hide_index=True, width="stretch", column_config={
            "Delivery rate": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d%%")})

    st.markdown("#### Battery levels")
    rows = sorted(({"Unit": k, "Power": "Battery" if TYPES[n["type"]]["drain"] else "Mains",
                    "Battery": n["battery"] if TYPES[n["type"]]["drain"] else None,
                    "Status": why_down(k, W.nodes, W.flood) or
                              ("Low" if k in low else "Working")}
                   for k, n in W.nodes.items()),
                  key=lambda r: (r["Battery"] is None, r["Battery"] or 0))
    st.dataframe(rows, hide_index=True, width="stretch", column_config={
        "Battery": st.column_config.ProgressColumn("Battery", min_value=0, max_value=100,
                                                   format="%d%%")})

    if admin and W.history:
        st.markdown("#### Step by step")
        cols = ["Step"] + [W.label(m) for m in W.messages]
        st.dataframe([{c: r.get(c, "-") for c in cols} for r in W.history],
                     hide_index=True, width="stretch")
    if details and W.messages:
        st.markdown("#### Technical data")
        st.dataframe([{"ID": m["id"], "Problem": m["text"] or "-", "Status": m["status"], "Steps": m["steps"],
                       "Radio time (ms)": m["ms"], "Latest decision": m["reason"]}
                      for m in W.messages], hide_index=True, width="stretch")

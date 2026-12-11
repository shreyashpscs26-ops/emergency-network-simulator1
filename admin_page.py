"""Admin console: password protected. Full control of the network."""
import hmac
import os
import time
import streamlit as st
from network import MAX_WATER, TYPES, HQ, new_node
from world import get_world
from common import view, STYLE, LIVE

W = get_world()
PASSWORD = os.environ.get("ADMIN_PASSWORD", "rescue2026")   # set ADMIN_PASSWORD to change it
state = st.session_state
st.markdown(STYLE, unsafe_allow_html=True)

if not state.get("admin_ok"):
    st.page_link("home_page.py", label="Home", icon=":material/arrow_back:")
    st.title("Admin console")
    with st.form("login"):
        typed = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in", type="primary"):
            if hmac.compare_digest(typed.encode(), PASSWORD.encode()):
                state.admin_ok = True
                st.rerun()
            time.sleep(1)
            st.error("Wrong password.")
    st.stop()

for key, value in {"water": W.flood["level"], "storm_on": W.storm,
                   "strength": int(W.storm_loss * 100), "dice": W.dice, "auto": W.auto}.items():
    state.setdefault(key, value)


def reset():
    W.reset()
    state.update(water=0.0, storm_on=False, strength=10, dice=False, auto=False)


st.title("Admin console")
st.caption(LIVE + "Drag equipment to move it. Click equipment or a link to break or repair it. "
           "Turn on Storm to weaken every signal. Use Water level on the map to see the flood gauge.", unsafe_allow_html=True)
names = list(W.nodes)

with st.sidebar:
    st.page_link("home_page.py", label="Home", icon=":material/arrow_back:")
    if st.button("Sign out", width="stretch"):
        state.admin_ok = False
        st.rerun()
    st.divider()
    st.markdown("**Send message**")
    source = st.selectbox("From", names)
    target = st.selectbox("To", names, index=names.index(HQ))
    priority = st.selectbox("Priority", [1, 2, 3], format_func={1: "SOS", 2: "Medical", 3: "Routine"}.get)
    if st.button("Send", width="stretch"):
        if source == target:
            st.warning("Pick two different points.")
        else:
            W.send(source, target, priority)

    st.divider()
    st.markdown("**Radio conditions**")
    if state.storm_on:
        W.storm_loss = st.slider("Storm strength (%)", 0, 60, step=10, key="strength",
                                 help="Extra packet loss the storm adds to every link, "
                                      "on top of the weaker signal.") / 100
    W.dice = st.toggle("Random packet loss", key="dice",
                       help="Off: a weak link needs more steps, the same every run. "
                            "On: each send is a dice roll.")

    st.divider()
    st.markdown("**Batteries**")
    powered = [k for k, n in W.nodes.items() if TYPES[n["type"]]["drain"]]
    unit = st.selectbox("Unit", powered)
    level = st.slider("Battery level (%)", 0, 100, 100, step=5)
    if st.button("Set battery", width="stretch"):
        W.nodes[unit]["battery"] = level
        W.event(f"Admin set {unit} battery to {level}%.")
    if st.button("Recharge all", width="stretch"):
        for k in powered:
            W.nodes[k]["battery"] = 100
        W.event("Admin recharged every battery.")

    st.divider()
    st.markdown("**Deploy equipment**")
    kind = st.selectbox("Type", ["relay", "phone", "tower"], format_func=str.title)
    if st.button("Deploy", width="stretch"):
        number = 1
        while f"Mobile {kind} {number}" in W.nodes:
            number += 1
        W.nodes[f"Mobile {kind} {number}"] = new_node(kind, 700, -900)
        W.event(f"Admin added Mobile {kind} {number}.")
        st.rerun()

with st.expander("Flood simulation", expanded=state.water > 0):
    level = st.slider("Flood water level (m above normal river level)", 0.0, MAX_WATER,
                      step=0.5, key="water",
                      help="Equipment goes down once the water reaches its mounting height.")
    W.flood["level"] = level
    dry = sorted((n["height"], k) for k, n in W.nodes.items() if n["height"] > level)
    st.caption(f"{len(W.nodes) - len(dry)} of {len(W.nodes)} units under water."
               + (f" Next to go under: {dry[0][1]} at {dry[0][0]:g} m." if dry else ""))

c1, c2, c3, c4, _ = st.columns([1, 1, 1, 1, 2])
if c1.button("Next step", type="primary", disabled=W.auto, width="stretch"):
    W.run_step()
c2.button("Reset", on_click=reset, width="stretch")
W.auto = c3.toggle("Auto run", key="auto")
storm = c4.toggle("Storm", key="storm_on",
                  help="Off: every signal is good. On: every signal turns fair or weak, "
                       "so messages need more steps.")
if storm != W.storm:
    W.storm = storm
    W.event("Storm started. Signals are now fair or weak." if storm
            else "Storm cleared. Signals are good again.")


@st.fragment(run_every=1.5)
def live():
    with W.lock:
        view(W, admin=True)


live()

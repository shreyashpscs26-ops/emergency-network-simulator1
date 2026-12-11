"""User view: watch the network and ask for help. Nothing here can change the network."""
import streamlit as st
from network import HQ
from world import get_world
from common import view, STYLE, LIVE

W = get_world()
state = st.session_state
state.setdefault("mine", [])
mine = state.mine
st.markdown(STYLE, unsafe_allow_html=True)
st.title("Emergency Message Network")
st.caption(LIVE + "User view. Ask for help from where you are and follow your messages on the map.",
           unsafe_allow_html=True)


def send_request():
    """Runs when the form is sent. The form then clears the description."""
    mine.append(W.send(state.where, HQ, state.urgency, state.problem.strip()))
    st.toast("Sent to Rescue HQ.")


with st.sidebar:
    st.page_link("home_page.py", label="Home", icon=":material/arrow_back:")
    st.markdown("**Ask for help**")
    st.selectbox("Where are you?", [k for k, n in W.nodes.items() if n["type"] == "phone"], key="where")
    st.selectbox("How urgent?", [1, 2, 3], key="urgency", format_func={
        1: "SOS: life in danger", 2: "Medical", 3: "Routine"}.get)
    with st.form("ask", border=False, clear_on_submit=True):   # sends the text and the button together
        st.text_area("Describe the problem (optional)", key="problem", max_chars=200, height=120,
                     placeholder="Water is rising. 12 people, one needs a doctor.")
        st.form_submit_button("Send to Rescue HQ", type="primary", width="stretch", on_click=send_request)
    st.caption("Messages move when the control room runs the network.")


@st.fragment(run_every=1.5)
def live():
    with W.lock:
        view(W, mine=mine)


live()

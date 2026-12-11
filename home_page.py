"""First page: what the problem is, then pick User or Admin."""
import base64
import streamlit as st

# The same unit icons the map uses (24 x 24 grid).
ICONS = {
    "phone":  '<rect x="7" y="3" width="10" height="18" rx="2"/><path d="M11 18h2"/>',
    "relay":  '<rect x="4" y="14" width="16" height="6" rx="1.5"/><path d="M12 14V8M8.5 8.5a5 5 0 0 1 7 0M6 6a8.5 8.5 0 0 1 12 0"/><path d="M8 17h.01"/>',
    "tower":  '<path d="M12 9v12M8 21l4-12 4 12M9.5 17h5M8.5 12a5 5 0 0 1 0-7M15.5 12a5 5 0 0 0 0-7"/><circle cx="12" cy="8.5" r="1"/>',
    "rescue": '<path d="M4 21V9l8-6 8 6v12zM12 10v7M8.5 13.5h7"/>',
}
# The route a message takes from Riverside to Rescue HQ on a clear day.
ROUTE = [("phone", "Riverside"), ("relay", "Relay 1"), ("relay", "Relay 5"),
         ("relay", "Relay 4"), ("tower", "Cell tower"), ("rescue", "Rescue HQ")]


def mesh_picture():
    """A small diagram of one message hopping to HQ. Returned as an image so it
    renders the same everywhere and keeps its own animation."""
    gap, left, y = 148, 50, 40
    xs = [left + gap * i for i in range(len(ROUTE))]
    parts = [f'<line x1="{a}" y1="{y}" x2="{b}" y2="{y}" stroke="#22c55e" stroke-width="2.5" '
             f'stroke-linecap="round" opacity=".75"/>' for a, b in zip(xs, xs[1:])]
    for x, (kind, name) in zip(xs, ROUTE):
        parts.append(
            f'<circle cx="{x}" cy="{y}" r="19" fill="#0f1620" stroke="#22c55e" stroke-width="2"/>'
            f'<g transform="translate({x - 10.5} {y - 10.5}) scale(.875)" fill="none" stroke="#22c55e" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[kind]}</g>'
            f'<text x="{x}" y="{y + 40}" text-anchor="middle" font-family="Segoe UI, Helvetica, Arial, sans-serif" '
            f'font-size="14" fill="#8b98a9">{name}</text>')
    hops = len(ROUTE) - 1
    frames = "".join(f"{i * 100 // hops}%{{transform:translateX({gap * i}px)}}"
                     f"{i * 100 // hops + 14}%{{transform:translateX({gap * (i + 1)}px)}}"
                     for i in range(hops))
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 100" width="840" height="100">'
           f'<style>.pkt{{animation:run 9s ease-in-out infinite,fade 9s linear infinite}}'
           f'@keyframes fade{{0%{{opacity:0}}3%{{opacity:1}}94%{{opacity:1}}100%{{opacity:0}}}}'
           f'@keyframes run{{{frames}100%{{transform:translateX({gap * hops}px)}}}}'
           f'@media (prefers-reduced-motion:reduce){{.pkt{{animation:none}}}}</style>'
           + "".join(parts) +
           f'<circle class="pkt" cx="{left}" cy="{y}" r="6" fill="#ef4444" stroke="#fff" stroke-width="2"/></svg>')
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


st.markdown(
    "<style>"
    ".block-container{max-width:900px;padding-top:3.5rem}"
    "[data-testid=stSidebar],[data-testid=stSidebarCollapsedControl]{display:none}"
    ".home-title{font-size:2.6rem;font-weight:650;letter-spacing:-.02em;line-height:1.15;margin:0}"
    ".home-lead{font-size:1.15rem;color:#9fb0c3;margin:.6rem 0 1.6rem}"
    ".home-pic{width:100%;height:auto;display:block;margin:0 0 2.2rem}"
    ".home-h{font-size:1.05rem;font-weight:600;margin:0 0 .35rem}"
    ".home-p{color:#b8c4d2;line-height:1.6;margin:0}"
    ".role{font-size:1.35rem;font-weight:600;margin:.1rem 0 .4rem}"
    ".role-p{color:#b8c4d2;line-height:1.55;margin:0 0 1rem}"
    "</style>", unsafe_allow_html=True)

st.markdown("<h1 class='home-title'>Emergency Message Network</h1>"
            "<p class='home-lead'>A rescue radio network that keeps help requests moving "
            "when phone networks fail.</p>"
            f"<img class='home-pic' alt='A help request hopping from Riverside through three relays "
            f"and the cell tower to Rescue HQ' src='{mesh_picture()}'>", unsafe_allow_html=True)

problem, answer = st.columns(2, gap="large")
problem.markdown("<p class='home-h'>The problem</p>"
                 "<p class='home-p'>In a flood or storm, cell towers lose power or go under water. "
                 "Phones show no signal, and people in shelters, on boats and in hill villages "
                 "cannot ask for help. Rescue teams cannot tell who is cut off.</p>",
                 unsafe_allow_html=True)
answer.markdown("<p class='home-h'>How the network helps</p>"
                "<p class='home-p'>Handheld radios, relays and towers pass each message from one unit "
                "to the next until it reaches Rescue HQ. If equipment floods, a battery runs out or a "
                "storm weakens the signal, the message takes another path or waits until it can move.</p>",
                unsafe_allow_html=True)

st.markdown("<div style='height:2.2rem'></div>", unsafe_allow_html=True)

def card(column):
    """A bordered box, as tall as its neighbour where Streamlit allows it."""
    try:
        return column.container(border=True, height="stretch")
    except Exception:
        return column.container(border=True)


user, admin = st.columns(2, gap="large")
with card(user):
    st.markdown("<p class='role'>User</p>"
                "<p class='role-p'>Send a help request from where you are, describe the problem, "
                "and follow your message on the map.</p>", unsafe_allow_html=True)
    if st.button("Continue as user", type="primary", width="stretch"):
        st.switch_page("user_page.py")
with card(admin):
    st.markdown("<p class='role'>Admin</p>"
                "<p class='role-p'>Run the network: move or break equipment, start a storm or a flood, "
                "and step through deliveries. Password required.</p>", unsafe_allow_html=True)
    if st.button("Continue as admin", width="stretch"):
        st.switch_page("admin_page.py")

# Emergency Message Network (version 9)

## Run
Open a terminal in the folder that contains app.py:

    py -m pip install -r requirements.txt

    py -m streamlit run app.py

The app opens on a first page that explains the problem and offers two choices. Both share one live network:
- **User**: anyone. Describe a problem, send a help request, watch the map (read-only), see only your own messages.
- **Admin** (`/admin`): password protected. Moves and breaks equipment, starts a storm or a flood, sets batteries,
  deploys units, steps or auto-runs the network.

Use the Home link at the top of the sidebar to get back to the first page.

Admin password: `rescue2026`. To change it, set it before starting:

    set ADMIN_PASSWORD=yourpassword        (Windows cmd)
    py -m streamlit run app.py

This is a demo-level login. Do not reuse a real password. Restart the server after updating the
files, because the shared network lives in memory.

## What is new in v9
- **First page** with the problem description and two options, User and Admin.
- **Describe the problem.** A user can add a short description (up to 200 characters) to a help request.
  It shows on the message card for the user and for the admin, and in the admin's technical table.
- **All signals start good.** In clear weather every link is good (-55 to -75 dBm, no loss). A strip above the
  stats shows the weather and how many links are good, fair and weak.
- **Storm option** (admin: the Storm switch next to Auto run). While it is on, every link drops to fair or weak
  (-76 to -90 dBm, longer links weaker), the map shows a Storm marker, and messages need more steps because
  weaker links lose more packets. Storm strength (sidebar) adds extra loss on top. Turn Storm off, or press
  Reset, and every signal is good again.
- The signal level once called "strong" is now called **good**.

## Added in v8
- **Water level is optional.** Tick Water level on the map toolbar to show the gauge; in the admin
  console the flood slider sits in a Flood simulation panel that opens by itself while water is rising.
- **Animations**: smooth packet travel with a glow and an arrival ripple, a pulse on units holding a
  message, a moving dash on the planned route, a live indicator, and a glow on each message's current
  position. Reduced-motion settings switch them off. The map only redraws when something changes.

## Added in v7
- **Dark theme** across both pages and the map.
- **Quieter map**: ordinary links are faint, links to down units are hidden, and signal (dBm) labels and
  unit details appear when you zoom in. Planned, used and cut links always show their labels.
  Each unit has a small battery bar under it at any zoom. The legend folds away.
- **Delivery rate** (and average steps to deliver) in the admin console, plus a Delivery by priority table.

## Added in v6
- **Battery %** on every battery unit on the map (bar and number), a battery table, a Low battery
  count (below 25%), and log lines when a battery runs low or empty. Admin can set a level or recharge all.
- **Public and admin pages** as above. Auto run keeps going on the server even when the admin page is closed.
- **15 units**: new Boat dock, Clinic, Hill village (phones) and Relay 5, 6, 7.

## Demo. Press Reset before each one.
1. User: send an SOS from Riverside and describe the problem. In Admin, turn on Auto run and watch both pages.
   All signals are good and the message arrives in 5 steps.
1b. Admin: turn on Storm. Every link turns fair or weak. Send the same SOS again: it now takes about 13 steps.
   Turn Storm off and the signals return to good.
2. Admin: click Relay 2, send and run. The log says it took another path and why.
3. Water level 5.5 m, send SOS from School shelter: it still reaches HQ through Relay 2, 4, the tower and Relay 7.
4. Water level 6.0 m: Relay 2 goes under and School shelter is cut off. The message is stored.
5. Relay 3 starts at 30%: send several messages through it and watch it drop below 25%.
6. Admin: Set battery for any unit to 0 and see the route change.

## Signal strength
Clear weather: every link in range is **good** (-75 dBm or better, no loss).
Storm: every link is **fair** (-75 to -85 dBm) or **weak** (below -85 dBm), and no link works beyond -90 dBm.
Closer units always hear each other better than distant ones. Without random loss, a lossy link needs more
steps (a 30% loss link takes 2).

## Files
| File | What it does |
|---|---|
| app.py | Starts the app and its three pages |
| user_page.py / admin_page.py | User view / password-protected console |
| common.py | Shared screen: stats, map, log, batteries |
| world.py | The shared network state and the step runner |
| network.py, sim.py | Radio, flood, routing, queue, battery |
| map/index.html | Diagram, water gauge, packet animation (Leaflet) |

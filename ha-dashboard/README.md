# Home Assistant dashboard in Ignition

An Ignition 8.3 Perspective project with one screen: a live copy of the Home Assistant "Main" dashboard
(tabs **Info** and **Lights**, dark theme). All data comes over Home Assistant's WebSocket API through the
daSocket module. There are no tags, database connections or Gateway settings in it.

- `haDashboard.zip`: import this into the gateway.
- `haDashboard/`: the same project as plain files, so changes can be reviewed in git. After changing
  anything there, rebuild the zip with `gradlew haDashboardZip`.

## Install it

1. Gateway web page > **Platform > System > Projects > Import Project**, choose
   `ha-dashboard\haDashboard.zip`, name the project `haDashboard`, click **Import**.
2. In the Designer, open the project library script `haDash.config`, set `URL` to your Home Assistant's
   address, and save. The address in this repo is only an example.
3. Open `http://<gateway-ip>:8088/data/perspective/client/haDashboard`.
4. Give it a Home Assistant long-lived access token, in one of two ways:
   - **Quick**: press the key button at the top right and paste it. It is kept in Gateway memory only,
     so you have to paste it again after a Gateway restart.
   - **Permanent**: store it as a Gateway secret, which is encrypted. Gateway web page >
     **Platform > Security > Secret Providers** > **Create Secret Provider +** > **Internal**, name it
     `HomeAssistant`. Then its three dots menu > **Manage Secrets** > **Create Secret +**, name `token`,
     and paste the token as the value. The screen connects by itself within 10 seconds.

The Home Assistant address, the entity names and the 12/24-hour
clock are settings at the top of the project library script `haDash.config`.

Anyone who can open the page can switch the lamp and replace the token. The project has no login; add one in
the Designer (Project Properties > Perspective > Permissions) if others can reach the gateway.

## How it works

| Part | What it does |
|------|--------------|
| Gateway timer script `haDashTick` | Runs `haDash.link.tick()` four times a second |
| `haDash.link` | Logs in, subscribes to the entities, asks for 24 hours of history, keeps it all in Gateway memory, and sends the lamp commands |
| `haDash.cards` | Turns a state into what a card shows: text, icon, color, gauge arc, graph line |
| `haDash.config` | Address, secret name, entities |
| View `Main` | The screen: a Tab Container with the cards |
| Views `Cards/Tile`, `Cards/Gauge`, `Cards/Clock` | One view per kind of Home Assistant card, used many times with different parameters |
| Stylesheet | Colors, sizes and the look of the toggle and slider |

One connection serves every open screen. When Home Assistant restarts, daSocket reconnects and logs in
again by itself, and the login answer makes `haDash.link` subscribe again.

To add a card: add its entity to `ENTITIES` in `haDash.config` (and to `TREND_ENTITIES` if it needs a graph),
then copy a card in the `Main` view and change its `params`. Icons are listed in `ICONS` in `haDash.cards`.

## Differences from Home Assistant

- Only the dashboard is copied: no side menu, and none of the header's edit, search and assist buttons.
- Clicking a card does not open Home Assistant's details window.
- Icons are fixed in the view, so an icon changed in Home Assistant does not change here.

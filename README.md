# Inside the BattleBox

**An interactive visual exploration of BattleBots weapon designs and fight outcomes.**

[Open the live dashboard](https://battlebots-wd5a.onrender.com/) · [View the source code](https://github.com/advaitnaresh/BattleBots)

Inside the BattleBox asks: **How do different weapon designs compare in fight outcomes and knockout results?** It brings together fight records, interactive 3D weapon schematics, and linked charts so viewers can explore the designs behind the numbers.

## Explore the dashboard

- **3D design lab:** Choose a weapon family or robot, rotate the model, inspect its components, and switch between available weapon variants. The models illustrate general mechanical designs; they are not measured replicas.
- **Weapon family outcomes:** Compare win rates using labeled wins and robot appearances. Click a bar to filter the other views while keeping the family comparison visible.
- **Knockout outcomes and matchups:** Compare knockout wins per robot appearance, with sample sizes shown and knockout counts available on hover. In the matchup matrix, a dash means no recorded fights; zero means fights occurred but the row family recorded no wins. Hover for recorded matchup totals.
- **Weapon variants and knockout timing:** Explore the original weapon descriptions and the elapsed times of recorded knockouts.
- **Fight explorer:** Inspect the underlying fights and follow links to the available source profiles.

Use the **stage**, **weapon family**, and **robot** filters to narrow the data. **Clear selection** resets the family and robot selections; it leaves the stage filter unchanged. The 3D view requires a browser with WebGL2 support; descriptive text remains available if the view cannot run.

## Data and interpretation

The dataset is an exploratory compilation of official **World Championship VII** robot profile observations for episodes **701–719**:

- **127 fights** are included after deduplication and the exclusions described below.
- The source extraction covers **48 of 50** scheduled robot profiles. Nine included fights involve at least one robot with an unknown weapon.
- **Four fights involving Starchild** were excluded when the unclassified family was removed. This also excludes those four results for its opponents; the original observations remain in the source data and the exclusions are recorded in the audit.
- Fight-stage labels are inferred from episode numbers and have not been fully verified against the official bracket. The dataset is not a verified complete season census.

Win rates count **robot appearances**, not independent fights. When two robots in the same family meet, that fight contributes one win and one loss to the family. Knockout timing includes only recorded knockouts with a time. Results are descriptive: differences in opponents, individual robots, driving, repairs, and sample sizes mean a weapon type alone cannot be credited with causing a win.

## Run locally

From the project directory, create a virtual environment and install the dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

On Windows, activate the environment with `.venv\Scripts\activate` instead. Open **http://127.0.0.1:8051/** in your browser. If port 8051 is already in use, stop the existing dashboard process or change the port in `app.py`.

## Project files

| Path | Purpose |
| --- | --- |
| `app.py` | Dash dashboard, linked charts, filters, and 3D model endpoint |
| `robot_schematic.py` | Procedural weapon and robot geometry |
| `assets/` | WebGL renderer, styling, and visual assets |
| `data/fights.csv` | Cleaned fight-level data used by the dashboard |
| `data/official_profiles.json` | Extracted profile observations and source URLs |
| `data/audit.json` | Counts, exclusions, conflicts, and dataset scope |
| `scripts/prepare_data.py` | Rebuilds the fight CSV and audit from profile observations |
| `scripts/fetch_profiles.py` | Optional source-page download for further auditing |
| `render.yaml` | Configuration for a Python web service on Render |

Run `python scripts/prepare_data.py` to regenerate `data/fights.csv` and `data/audit.json` from the included observations. The optional fetch script requires internet access and does not automatically regenerate `official_profiles.json`.

## Hosting

The dashboard runs on Render because Dash callbacks and the 3D model endpoint require a Python server. A free Render instance may take a minute or longer to wake after inactivity, so open the dashboard before a presentation. This service was connected using the public repository URL; future code changes require a manual deploy unless a Git provider connection or Blueprint is configured for automatic deployment.

The included `render.yaml` supplies the build and start commands for a compatible Python web service. The older `Inside_the_BattleBox_Interactive.html` slide companion predates the current 127-fight dataset; its numerical claims should be refreshed before it is used for a final presentation.

## Sources and credits

- [Official BattleBots World Championship VII robot profiles](https://battlebots.com/world-championship-vii-robots/)
- [BattleBots fight schedule](https://battlebots.com/fights/)
- [BattleBots championship bracket](https://battlebots.com/bracket/)

Robot artwork and 3D schematics are illustrative. This is an independent academic project and is not affiliated with BattleBots.

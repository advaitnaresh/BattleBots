# Inside the BattleBox

**Live dashboard:** https://battlebots-wd5a.onrender.com/

An exploratory visualization of BattleBots World Championship VII fight outcomes and robot weapon designs. The data is drawn from official robot profiles and is not yet a verified complete season census.

## Run locally

```bash
cd BattleBots
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:8051/. Choose a stage, weapon family, or robot. Click a family bar to update the other views and use Clear selection to reset the family and robot (the stage remains selected). Hover over marks for details. The family comparison keeps other families visible. The matchup matrix reports row-family wins against column-family opponents; hover to see the total number of recorded fights between those families. Unknown weapons are excluded from that matrix. The weapon-variants chart preserves the original profile descriptions and shows the 12 most frequent variants by robot appearance; choosing a family narrows it to that family's descriptions. The fight explorer links back to the source profiles.

The interactive design section contains procedural 3D CAD schematics for nine displayed weapon families and their key mechanical variants (disc, drum, eggbeater, and tall bar vertical spinners; horizontal bars, undercutters, and horizontal drums; wedge flippers; articulated hammer saws; hydraulic crushers and lifter/grapplers; overhead hammers; hybrid/combo designs; sliding punchers; full-body shell spinners). Select a weapon family button to filter the dashboard and switch between mechanical architectures, drag to orbit, scroll to zoom, hover or click parts for component notes, or toggle Animate, Explode, Labels, and CAD Edges. Selecting a specific robot in the filter bar automatically displays its matching illustrative archetype. The shapes are explanatory illustrations, not measured replicas or a physical fight simulation. An unmodeled placeholder is displayed for Unknown profiles. The model descriptions and selection buttons provide a text-based alternative when WebGL2 is unavailable. Charts use 2D positions for more reliable numerical comparison.

## Data and limitations

`data/official_profiles.json` contains extracted official robot profile observations with source URLs, original weapon descriptions, and episode results. The extraction covers 48 of 50 scheduled profile URLs; the two missing profiles are Captain Shrederator and Death Roll. `scripts/prepare_data.py` normalizes aliases, combines duplicate reports of the same bout, retains provenance, and writes `data/fights.csv` and `data/audit.json`. The committed CSV includes 127 distinct episode 701–719 fights, with nine involving at least one robot whose weapon is unknown. Four fights involving Starchild (whose profile describes a Thwackbot) are deliberately excluded because its family was unclassified; the original profile observations remain in the source data. This exclusion also removes its opponents’ results from the analysis. This is not a verified complete census. Stage labels are inferred from episode number and must be checked against the official bracket; names, mappings, outcome disagreements, and event scope also need review before making final claims. Episode 725 and unaired entries are excluded. KO times are conditional on recorded knockouts. Weapon family classifications are interpretive; original descriptions are retained in the explorer.

`python scripts/prepare_data.py` rebuilds the CSV from the included observations. `scripts/fetch_profiles.py` downloads source HTML for further auditing; it does not reconstruct `official_profiles.json` automatically. An internet connection is required for that optional download.

Results are observational. Different robots, opponent matchups, repairs, driving, tournament selection and small samples prevent attributing outcomes to weapon type alone. Family comparison rates count robot appearances, not independent fights; a fight within one family contributes two appearances.

## Sources and credits

- BattleBots WCVII match schedule: https://battlebots.com/fights/
- Official robot profiles: https://battlebots.com/world-championship-vii-robots/
- Official tournament bracket: https://battlebots.com/bracket/
- Generated robot artwork is illustrative, not an image of actual competitors. Independent academic project, not affiliated with BattleBots.

## Presentation and deployment

`PRESENTATION_GUIDE.md` contains a timed, approximately six-minute live-demo script and a five-minute fallback. `Inside_the_BattleBox_Interactive.html` is an older slide companion; its data values predate the current 127-fight analysis and should be updated before use in a final presentation.

`render.yaml` configures a Python web service. After linking the GitHub repository to a Render account, deploy the blueprint or create a Python web service with `pip install -r requirements.txt` as the build command and `gunicorn app:server --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120` as the start command. A web server is required for the Dash callbacks and 3D model endpoint; GitHub Pages alone cannot run them.

# Inside the BattleBox

**An interactive visual exploration of BattleBots weapon designs and fight outcomes.**

[Run the dashboard locally](#run-locally) · [View the source code](https://github.com/advaitnaresh/BattleBots)

Inside the BattleBox asks: **How do different weapon designs compare in fight outcomes and knockout results?** It brings together fight records, interactive 3D weapon schematics, and linked charts so viewers can explore the designs behind the numbers.

## Explore the dashboard

- **3D design lab:** Choose a weapon family or robot, rotate the model, inspect its components, and switch between available weapon variants. The selected season's recorded family determines the model; when several families are present, the latest recorded family is shown. The models illustrate general mechanical designs; they are not measured replicas.
- **Weapon family outcomes:** Compare win rates using labeled wins and robot appearances. Click a bar or use the keyboard-accessible family filter to update the other views while keeping the comparison visible. A white outline and selected label identify the active bar.
- **Knockout outcomes and matchups:** Compare knockout wins per robot appearance, with sample sizes shown and knockout counts available on hover. The matchup matrix shows the row family's win rate and wins/fights against each opponent. Ø means no fight in the current selection; zero means fights occurred but the row family recorded no wins. A dash marks a within-family pairing.
- **Across seasons:** Compare the selected family's win rate and appearance counts for each included season. Points are not joined across years because coverage is incomplete.
- **Weapon variants and knockout timing:** Explore the original weapon descriptions and the elapsed times of recorded knockouts.
- **Fight explorer:** Inspect the underlying fights and follow links to the available source profiles.

Use the **season**, **stage**, **weapon family**, and **robot** filters to narrow the data. **Clear selection** resets the family and robot selections; it leaves season and stage unchanged. The 3D view requires a browser with WebGL2 support; descriptive text remains available if the view cannot run.

The matchup matrix also has an expandable accessible table. It mirrors the active filters and spells out win rates, counts, no-fight cells, and within-family pairings with row and column headers.

## Data and interpretation

The dataset is a **partial compilation** of 627 one-on-one fights across eight seasons. It combines official season-specific robot descriptions with season-result tables and episode summaries from Wikipedia; the original 2023 subset uses official World Championship VII robot histories:

- The six earlier seasons contribute **456 fights**: 2015 (17), 2016 (40), 2018 (95), 2019 (105), 2020 (94), and 2021–22 (105). In 515 distinct earlier-season candidates, 24 lacked an exact season-specific profile match 53 had at least one unclassified weapon description, and one had a disputed finish method; these fights were initially excluded; five 2015 Tombstone fights were subsequently recovered from official match history. Fourteen additional fights were recovered from official robot histories and reviewed with episode accounts; some automatically unpaired result mentions were recovered by manual review; other mentions and multi-robot fights remain outside the dataset. The exclusions can bias the results.
- **44 Pro League fights** from 2026 are included, with winners sourced to public fight records, tournament coverage, and official footage. All 44 finish methods are classified using published fight accounts; tap-outs are recorded separately from count-out knockouts. Fight-specific weapon classifications are used when supported; HyperShock used Crusher Shock against Minotaur.
- **127 fights** are included from 2023. The original extraction covered **48 of 50** scheduled profiles. The official WCVII profiles for Death Roll and Captain Shrederator were subsequently recovered, filling the nine missing weapon classifications. Four fights involving Starchild were excluded with the unclassified family, also removing those opponents' results.
- Earlier-season stage labels are **not verified**; the 2023 labels are inferred from episode numbers. Not all seasons, episodes, robots, or available fights are represented.
- The same robot may appear repeatedly, and its fight-specific weapon configuration may differ from its season profile. Groupings are a documented interpretation, not official weapon categories. Official profiles corroborated the outcomes of 282 episode-matched fights and supplied 136 previously missing knockout times. Four knockout times with conflicting sources are kept missing, including Tombstone vs Bronco in 2015. Across all included fights, 397 have a documented knockout result; 352 have a recorded knockout time. Nine end in a tap-out. Uppercut is grouped with vertical spinners by mechanism while its original profile label is retained.
- The interface normalizes verified robot-name spelling and capitalization variants for filtering; original names remain in the source CSVs.

Win rates count **robot appearances**, not independent fights. When two robots in the same family meet, that fight contributes one win and one loss to the family. Knockout rates use only fights with documented KO, judges’ decision, or tap-out methods; the denominator excludes unknown methods, whose selective availability can bias the comparison. Knockout timing includes only recorded knockouts with a time. Results are descriptive: differences in opponents, individual robots, driving, repairs, and sample sizes mean a weapon type alone cannot be credited with causing a win.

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
| `data/pro_league_2026_recoveries.json` | 44 Pro League results with documented or unknown finish methods |
| `data/historical_profile_recoveries.json` | Fourteen reviewed historical fights with source links |
| `data/fights_wc7.csv` | Preserved 2023 dataset before the multi-season merge |
| `data/tombstone_2015_recoveries.json` | Five reviewed 2015 fight recoveries |
| `data/wcvii_profile_recoveries.json` | Two recovered official WCVII profiles and weapon classifications |
| `data/multi_season_candidates.csv` | Earlier-season rows matched to season-specific profiles |
| `data/multi_season_audit.json` | Earlier-season coverage and excluded or ambiguous records |
| `data/official_validation_audit.json` | Episode-matched official-profile validation and source conflicts |
| `data/official_time_proposals.csv` | Additional knockout times linked to official profiles |
| `data/official_profiles.json` | Extracted profile observations and source URLs |
| `data/audit.json` | Legacy World Championship VII audit |
| `scripts/prepare_data.py` | Rebuilds the fight CSV and audit from profile observations |
| `scripts/expand_seasons.py` | Builds earlier-season candidates from downloaded season HTML; requires Pandas and lxml |
| `scripts/merge_seasons.py` | Combines the preserved WCVII subset, earlier-season candidates, and reviewed timing data |
| `scripts/reconcile_official_profiles.py` | Compares episode-matched outcomes against downloaded official profile pages; requires Pandas and lxml |
| `scripts/fetch_profiles.py` | Optional source-page download for further auditing |
| `render.yaml` | Configuration for a Python web service on Render |

The application reads the checked-in `data/fights.csv` directly. To reproduce the merged file from its included inputs, run `python scripts/merge_seasons.py`. **Do not run `scripts/prepare_data.py` on the merged file:** it recreates the original WCVII-only dataset. The earlier-season extractor accepts a directory of season-result and robot-index HTML snapshots and an output directory; its module docstring describes usage. HTML retrieval and classification require review and are not an automatic claim of complete coverage.

## Hosting

The dashboard can run on Render because Dash callbacks and the 3D model endpoint require a Python server. A free Render instance may take a minute or longer to wake after inactivity. The existing Render service was connected using the public repository URL and requires a manual deploy for repository updates unless a Git provider connection or Blueprint is configured for automatic deployment. The live dashboard is available at https://battlebots-wd5a.onrender.com/.

The included `render.yaml` supplies the build and start commands for a compatible Python web service. The older `Inside_the_BattleBox_Interactive.html` slide companion predates the multi-season dataset and should not be used for current numerical claims.

## Sources and credits

- [Official BattleBots World Championship VII robot profiles](https://battlebots.com/world-championship-vii-robots/)
- [BattleBots fight schedule](https://battlebots.com/fights/)
- [BattleBots championship bracket](https://battlebots.com/bracket/)
- [BattleBots television season results, beginning with 2015](https://en.wikipedia.org/wiki/BattleBots_season_6) (episode summaries and result tables; television seasons 6–11)
- [Team Valkyrie's undercutter description](https://www.valkyriebattlebots.com/about-valkyrie) (classification of undercutters as horizontal spinners)

Robot artwork and 3D schematics are illustrative. This is an independent academic project and is not affiliated with BattleBots.

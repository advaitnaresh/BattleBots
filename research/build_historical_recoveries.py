"""Materialize the reviewed official-profile recoveries using season-specific types."""
import csv
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
with (root / 'data/fights.csv').open(newline='') as f:
    old = list(csv.DictReader(f))
types = {}
for r in old:
    for side in ('winner', 'loser'):
        types[(r['year'], r[side])] = (r[side + '_type'], r[side + '_family'])
with (root / 'research/official_profile_new_fight_candidates.csv').open(newline='') as f:
    candidates = list(csv.DictReader(f))
refs = {
    'Deep Six': 'https://doorfliesopen.com/2019/08/01/battlebots-beat-alexa-play-despacito/',
    'MadCatter': 'https://battlebots.fandom.com/wiki/MadCatter',
    'Marvin': 'https://battlebotsupdate.com/battlebots-s9-e12/',
    'Falcon': 'https://battlebotsupdate.com/battlebots-s9-e12/',
    'Valkyrie': 'https://battlebots.com/robot/petunia-2019/',
    'Free Shipping': 'https://battlebotsupdate.com/battlebots-s9-e13/',
    'Minotaur': 'https://en.wikipedia.org/wiki/BattleBots_season_9',
    'Black Dragon': 'https://battlebots.com/tournament/battlebots-2020-world-championship/',
    'JackPot': 'https://battlebotsupdate.com/battlebots-s11-unaired-fights-part-1/',
    'Shatter!': 'https://battlebotsupdate.com/battlebots-s11-unaired-fights-part-1/',
    'Claw Viper': 'https://battlebotsupdate.com/battlebots-s11-unaired-fights-part-1/',
    'Retrograde': 'https://hugebattlebots.com/team-huge-battlebots-blog/huge-vs-retrograde-2021-fight-2',
    'SMEEEEEEEEEEEEE': 'https://doorfliesopen.com/2022/08/11/battlebots-beat-the-original-legend-killer/',
    'Defender': 'https://battlebotsupdate.com/battlebots-s11-unaired-fights-part-2/',
}
result = []
for c in candidates:
    wt, wf = types[(c['year'], c['winner'])]
    lt, lf = types[(c['year'], c['loser'])]
    assert (wf, lf) == (c['winner_family'], c['loser_family'])
    method = 'JD' if c['winner'] == 'Free Shipping' else c['method']
    seconds = '' if c['winner'] in ('Free Shipping', 'Retrograde') else c['ko_seconds']
    sources = list(dict.fromkeys(c['source_urls'].split(' | ') + [refs[c['winner']]]))
    result.append(dict(year=int(c['year']), episode=int(c['episode']), winner=c['winner'],
                       loser=c['loser'], winner_type=wt, loser_type=lt,
                       winner_family=wf, loser_family=lf, method=method,
                       ko_seconds=seconds, sources=sources))
assert len(result) == 14
(root / 'data/historical_profile_recoveries.json').write_text(json.dumps(result, indent=2) + '\n')

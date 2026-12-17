"""Merge audited historic candidates with the preserved WCVII records."""
import csv
import json
import re
import unicodedata
from pathlib import Path

root = Path(__file__).resolve().parents[1]
data = root / 'data'
with (data / 'fights_wc7.csv').open(newline='') as f:
    current = list(csv.DictReader(f))
with (data / 'multi_season_candidates.csv').open(newline='') as f:
    historic = list(csv.DictReader(f))
with (data / 'official_time_proposals.csv').open(newline='') as f:
    timing = {(r['year'], r['episode'], r['winner'], r['loser']): r for r in csv.DictReader(f)}
validation = json.loads((data / 'official_validation_audit.json').read_text())
time_conflicts = {tuple(c['id']) for c in validation['conflicts'] if c['kind'] == 'KO time'}
recoveries = json.loads((data / 'wcvii_profile_recoveries.json').read_text())

def norm(name):
    name = unicodedata.normalize('NFKD', name).encode('ascii','ignore').decode().lower()
    return re.sub(r'[^a-z0-9]', '', name)
records = []
for row in current:
    row['year'] = '2023'
    sources = row['source_urls'].split(' | ')
    for side in ('winner', 'loser'):
        profile = recoveries.get(row[side])
        if profile and row[f'{side}_family'] == 'Unknown':
            row[f'{side}_type'] = profile['type']
            row[f'{side}_family'] = profile['family']
            if profile['source_url'] not in sources:
                sources.append(profile['source_url'])
    row['source_urls'] = ' | '.join(sources)
    row['source_count'] = str(len(sources))
    records.append(row)
for row in historic:
    pair = sorted((norm(row['winner']), norm(row['loser'])))
    identity = (int(row['year']), int(row['episode']), *pair)
    match = timing.get((row['year'], row['episode'], row['winner'], row['loser']))
    seconds = '' if identity in time_conflicts else (match['ko_seconds'] if match else row['ko_seconds'])
    sources = [row['fight_source'], row['winner_profile'], row['loser_profile']]
    if match and match['source_url'] not in sources:
        sources.append(match['source_url'])
    records.append({
        'year': row['year'], 'episode': row['episode'],
        # The matching source provides results but does not systematically
        # identify the tournament stage. Do not infer it from an episode number.
        'stage': 'Stage not verified',
        'winner': row['winner'], 'loser': row['loser'],
        'winner_type': row['winner_type'], 'loser_type': row['loser_type'],
        'winner_family': row['winner_family'], 'loser_family': row['loser_family'],
        'method': row['method'], 'ko_seconds': seconds,
        'source_urls': ' | '.join(sources),
        'source_count': str(len(sources)),
    })
fields = ['year', 'episode', 'stage', 'winner', 'loser', 'winner_type', 'loser_type', 'winner_family', 'loser_family', 'method', 'ko_seconds', 'source_urls', 'source_count']
with (data / 'fights.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
print(f'{len(records)} fights: {len(current)} in 2023 and {len(historic)} earlier')

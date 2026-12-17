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
# Correct Uppercut’s mechanical family while preserving the original profile label.
# BattleBots profiles say "Puncher"; the machine uses a vertical spinning bar.
# Sources: https://battlebots.com/robot/uppercut-2019/ and
# https://battlebots.fandom.com/wiki/Uppercut
for row in records:
    for side in ('winner', 'loser'):
        if norm(row[side]) == 'uppercut':
            row[f'{side}_family'] = 'Vertical spinner'
            sources = row['source_urls'].split(' | ')
            ref = 'https://battlebots.fandom.com/wiki/Uppercut'
            if ref not in sources:
                sources.append(ref)
            row['source_urls'] = ' | '.join(sources)
            row['source_count'] = str(len(sources))
# Verified 2015 Tombstone results; one disputed KO time remains unknown.
for row in json.loads((data / 'tombstone_2015_recoveries.json').read_text()):
    records.append({
        'year': str(row['year']), 'episode': str(row['episode']),
        'stage': 'Stage not verified', 'winner': row['winner'], 'loser': row['loser'],
        'winner_type': row['winner_type'], 'loser_type': row['loser_type'],
        'winner_family': row['winner_family'], 'loser_family': row['loser_family'],
        'method': row['method'], 'ko_seconds': row['ko_seconds'] or '',
        'source_urls': ' | '.join(row['sources']), 'source_count': str(len(row['sources'])),
    })
# Additional one-on-one season fights reviewed against official match histories.
# Source disagreements are resolved explicitly in the review file, not inferred.
for row in json.loads((data / 'historical_profile_recoveries.json').read_text()):
    records.append({
        'year': str(row['year']), 'episode': str(row['episode']),
        'stage': 'Stage not verified', 'winner': row['winner'], 'loser': row['loser'],
        'winner_type': row['winner_type'], 'loser_type': row['loser_type'],
        'winner_family': row['winner_family'], 'loser_family': row['loser_family'],
        'method': row['method'], 'ko_seconds': row['ko_seconds'] or '',
        'source_urls': ' | '.join(row['sources']), 'source_count': str(len(row['sources'])),
    })
# Pro League results can contribute to win rates even if the finish method
# remains unknown. Never infer knockout wins from missing finish methods.
for row in json.loads((data / 'pro_league_2026_recoveries.json').read_text()):
    records.append({
        'year': '2026', 'episode': str(row['episode']), 'stage': row['stage'],
        'winner': row['winner'], 'loser': row['loser'],
        'winner_type': row['winner_type'], 'loser_type': row['loser_type'],
        'winner_family': row['winner_family'], 'loser_family': row['loser_family'],
        'method': row['method'], 'ko_seconds': '',
        'source_urls': ' | '.join(row['sources']), 'source_count': str(len(row['sources'])),
    })
identities = [(r['year'], tuple(sorted((norm(r['winner']), norm(r['loser'])))), r['episode']) for r in records]
assert len(identities) == len(set(identities)), 'Duplicate season, episode and matchup'
records.sort(key=lambda r: (int(r['year']), int(r['episode']), r['winner']))
fields = ['year', 'episode', 'stage', 'winner', 'loser', 'winner_type', 'loser_type', 'winner_family', 'loser_family', 'method', 'ko_seconds', 'source_urls', 'source_count']
with (data / 'fights.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
print(f'{len(records)} fights after verified recoveries and classification corrections')

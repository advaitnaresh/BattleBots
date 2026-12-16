"""Merge audited historic candidates with the preserved WCVII records."""
import csv
from pathlib import Path

root = Path(__file__).resolve().parents[1]
data = root / 'data'
with (data / 'fights_wc7.csv').open(newline='') as f:
    current = list(csv.DictReader(f))
with (data / 'multi_season_candidates.csv').open(newline='') as f:
    historic = list(csv.DictReader(f))
records = []
for row in current:
    row['year'] = '2023'
    records.append(row)
for row in historic:
    records.append({
        'year': row['year'], 'episode': row['episode'],
        # The matching source provides results but does not systematically
        # identify the tournament stage. Do not infer it from an episode number.
        'stage': 'Stage not verified',
        'winner': row['winner'], 'loser': row['loser'],
        'winner_type': row['winner_type'], 'loser_type': row['loser_type'],
        'winner_family': row['winner_family'], 'loser_family': row['loser_family'],
        'method': row['method'], 'ko_seconds': row['ko_seconds'],
        'source_urls': ' | '.join([row['fight_source'], row['winner_profile'], row['loser_profile']]),
        'source_count': '3',
    })
fields = ['year', 'episode', 'stage', 'winner', 'loser', 'winner_type', 'loser_type', 'winner_family', 'loser_family', 'method', 'ko_seconds', 'source_urls', 'source_count']
with (data / 'fights.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
print(f'{len(records)} fights: {len(current)} in 2023 and {len(historic)} earlier')

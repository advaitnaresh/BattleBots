"""Transcribe the public Pro League archive into a review queue, not analysis data."""
import csv
from pathlib import Path

SOURCE = 'https://chromefight.com/tournaments/battlebots-pro-league-2026/'
VIDEO = 'https://www.youtube.com/watch?v=PuSRBK444WY'
# Episode, robot A, robot B, reported winner. No methods are supplied by the archive.
data = '''
116|Minotaur|Witch Doctor|Witch Doctor
116|The Twins|Manta|The Twins
115|Orbitron|Manta|Manta
115|MadCatter|Witch Doctor|Witch Doctor
114|Minotaur|TerrorTops|Minotaur
114|Golden Fury|The Twins|The Twins
108|TerrorTops|Skorpios|TerrorTops
107|Valkyrie|Manta|Manta
107|Magnitude|MadCatter|MadCatter
106|Minotaur|Huge|Minotaur
104|Minotaur|Bloodsport|Minotaur
103|TerrorTops|Valkyrie|TerrorTops
102|Skorpios|Manta|Manta
102|Tombstone|MadCatter|MadCatter
117|Manta|Minotaur|
117|Witch Doctor|The Twins|
112|Ribbot|Orbitron|
112|HyperShock|Minotaur|
112|Witch Doctor|Switchback|
111|End Game|Death Roll|
111|Copperhead|The Twins|
111|MadCatter|Disarray|
110|Calypso|Magnitude|
110|Valkyrie|Skorpios|
110|Golden Fury|Malice|
109|Manta|TerrorTops|
109|Cobalt|Jackpot|
109|Huge|Bloodsport|
108|Switchback|Orbitron|
108|The Twins|Jackpot|
107|End Game|Golden Fury|
106|Ribbot|Witch Doctor|
106|Death Roll|Malice|
105|Disarray|Calypso|
105|Copperhead|Cobalt|
105|Bloodsport|HyperShock|
104|Cobalt|The Twins|
104|Orbitron|Witch Doctor|
103|Switchback|Ribbot|
103|Magnitude|Disarray|
102|Jackpot|Copperhead|
101|Golden Fury|Death Roll|
101|Huge|HyperShock|
101|End Game|Malice|
'''
rows = [line.strip().split('|') for line in data.strip().splitlines()]
assert len(rows) == 44 and sum(bool(row[3]) for row in rows) == 14
output = Path(__file__).with_name('pro_league_2026_candidates.csv')
with output.open('w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['year', 'episode_as_reported', 'robot_a', 'robot_b', 'reported_winner', 'finish_method', 'review_status', 'archive_url', 'official_video'])
    for episode, a, b, winner in rows:
        status = 'winner reported by archive; verify footage' if winner else 'winner and method pending'
        w.writerow(['2026', episode, a, b, winner, '', status, SOURCE, VIDEO])
print(f'Wrote {len(rows)} candidate fights to {output}')

"""Check historic fight results against saved official profile pages.

Usage: python scripts/reconcile_official_profiles.py PROFILE_CACHE OUTPUT_DIR
PROFILE_CACHE contains HTML files and a manifest of (URL, path, status).
Only episode-specific one-on-one records are matched; specials and rematches
without an episode identifier are excluded. The output is a reviewable proposal,
not an automatic overwrite of the input dataset.
"""
import csv
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)


def key(value):
    value = unicodedata.normalize('NFKD', str(value)).encode('ascii', 'ignore').decode().lower()
    value = re.sub(r'[^a-z0-9]', '', value)
    if re.fullmatch(r'sme{3,}', value):
        return 'smee'
    return {'sonofwhyachisow':'sonofwhyachi','gamma9fromouterspace':'gamma9','riperoni':'ripperoni'}.get(value, value)


def identity(year, episode, a, b):
    return int(year), int(episode), *sorted((key(a), key(b)))


data = pd.read_csv(ROOT / 'data/multi_season_candidates.csv')
rows = {identity(r.year, r.episode, r.winner, r.loser):r for r in data.itertuples()}
observations = defaultdict(list)
manifest = json.loads((CACHE / 'manifest.json').read_text())
for url, filename, status in manifest:
    if status not in ('ok', 'cached'):
        continue
    try:
        tables = pd.read_html(filename)
        table = next(t for t in tables if {'Season','Round','Matchup','Results'}.issubset(t.columns))
    except (ValueError, StopIteration, ImportError):
        continue
    for row in table.itertuples(index=False):
        try:
            year = int(str(row.Season))
        except ValueError:
            continue
        if year not in (2018, 2019, 2020, 2021):
            continue
        episode = re.fullmatch(r'Episode\s+(\d+)', str(row.Round).strip(), re.I)
        names = re.split(r'\s+vs\.?\s+', str(row.Matchup), flags=re.I)
        result = re.fullmatch(r'(.+?)\s+by\s+(KO|JD)(?:\s+(.*))?', str(row.Results).strip(), re.I)
        if not episode or len(names)!=2 or not result:
            continue
        ep = int(episode.group(1))
        if ep >= 100:
            ep %= 100
        record_id = identity(year, ep, *names)
        if record_id not in rows:
            continue
        rec = rows[record_id]
        time_text = result.group(3) or ''
        match_time = re.fullmatch(r'(?:(\d+)m)?(?:(\d+)s)?', time_text)
        seconds = (int(match_time.group(1) or 0)*60+int(match_time.group(2) or 0)) if time_text and match_time else None
        observations[record_id].append({'url':url, 'winner':result.group(1), 'method':result.group(2).upper(), 'seconds':seconds,
                                        'agrees':key(result.group(1))==key(rec.winner) and result.group(2).upper()==rec.method})

proposals=[]; conflicts=[]; corroborated=0
for ident, obs in observations.items():
    rec = rows[ident]
    if any(not item['agrees'] for item in obs):
        conflicts.append({'id':ident,'kind':'winner or method','observations':obs});continue
    corroborated += 1
    times={item['seconds'] for item in obs if item['seconds'] is not None}
    if rec.method!='KO' or not times:
        continue
    existing = None if pd.isna(rec.ko_seconds) else int(rec.ko_seconds)
    if len(times)>1 or (existing is not None and existing not in times):
        conflicts.append({'id':ident,'kind':'KO time','existing':existing,'observations':obs});continue
    if existing is None:
        seconds=next(iter(times)); source=next(item['url'] for item in obs if item['seconds']==seconds)
        proposals.append({'year':ident[0],'episode':ident[1],'winner':rec.winner,'loser':rec.loser,'ko_seconds':seconds,'source_url':source})

fields=['year','episode','winner','loser','ko_seconds','source_url']
with (OUT/'official_time_proposals.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(proposals)
(OUT/'official_validation_audit.json').write_text(json.dumps({'profiles_fetched':sum(s in ('ok','cached') for _,_,s in manifest),
    'matched_fights':len(observations),'corroborated_fights':corroborated,'proposed_missing_times':len(proposals),'conflicts':conflicts},indent=2))
print(f'{len(observations)} episode-matched fights; {corroborated} agree on outcome; {len(proposals)} missing times proposed; {len(conflicts)} conflicts to review')

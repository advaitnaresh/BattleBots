"""Build a reviewable multi-season candidate from saved public season pages.

Run with the bundled scientific Python (lxml and pandas required):
    python scripts/expand_seasons.py /path/to/source-html /path/to/output-directory

This produces candidates and an audit; it does not overwrite the live dataset.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import pandas as pd
from lxml import html

SOURCES = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
YEARS = {6: 2015, 7: 2016, 8: 2018, 9: 2019, 10: 2020, 11: 2021}
INDEX = {2015: 'season-1-robots', 2016: 'season-2-robots', 2018: '2018-season-robots', 2019: '2019-season-robots', 2020: '2020-season-robots', 2021: '2021-season-robots'}


def clean(value):
    return ' '.join(str(value).split())


def key(value):
    value = unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode().lower()
    value = re.sub(r'[^a-z0-9]', '', value)
    if re.fullmatch(r'sme{3,}', value):
        return 'smee'
    aliases = {'sonofwhyachisow': 'sonofwhyachi', 'gamma9fromouterspace': 'gamma9', 'rotator': 'rotator', 'riperoni': 'ripperoni'}
    return aliases.get(value, value)


def family(value):
    """Conservative classification: ambiguous descriptions stay unclassified."""
    value = value.lower().replace('-', ' ')
    if any(w in value for w in ['modular', 'combination', 'bi weapon', 'multifunction', 'hybrid', 'configurable', 'swiss army', 'kinetic ring spinning flipper', 'lifter / vertical']):
        return 'Mixed / modular'
    if 'hammer saw' in value or 'hammersaw' in value:
        return 'Hammer saw'
    if 'horizontal' in value:
        return 'Horizontal spinner'
    if re.search(r'full bod(?:y|ied)|shell spinner', value) and 'drum' not in value:
        return 'Full-body spinner'
    if any(w in value for w in ['vertical', 'drum', 'egg beater', 'eggbeater', 'beater']):
        return 'Vertical spinner'
    if any(w in value for w in ['flipper', 'launcher']):
        return 'Flipper'
    if 'hammer' in value or 'axe' in value:
        return 'Hammer'
    if any(w in value for w in ['lifter', 'grappl', 'crusher', 'krusher', 'clamp']):
        return 'Control / crusher'
    if 'puncher' in value:
        return 'Puncher'
    return None


def profiles(year):
    result = {}
    for node in html.parse(str(SOURCES / f'robots_{year}.html')).xpath('//div[contains(@class,"excerpt")]'):
        text = clean(node.text_content())
        name = re.search(r'Robot:\s*(.*?)(?=\s+(?:Builder|Team Captain|Type):)', text)
        typ = re.search(r'\bType:\s*(.*?)(?=\s+(?:Job|Team|Builder|Hometown|Sponsors|Website):)', text)
        if not (name and typ):
            continue
        # Link directly to the specific profile rather than only the season index.
        parent = node
        for _ in range(6):
            candidates = parent.xpath('.//a[contains(@href,"/robot/")]/@href')
            if candidates:
                break
            parent = parent.getparent()
            if parent is None:
                break
        result[key(name.group(1))] = {'robot': name.group(1), 'type': typ.group(1), 'family': family(typ.group(1)), 'url': candidates[0] if candidates else f'https://battlebots.com/{INDEX[year]}/'}
    return result


def method(value):
    if re.search(r'\bKO\b', value, re.I):
        return 'KO'
    if re.search(r'\b(?:UD|SD|JD)\b|decision', value, re.I):
        return 'JD'
    return None


def candidates_from_cards(season):
    rows, skipped = [], []
    tree = html.parse(str(SOURCES / f'season_{season}.html'))
    for row in tree.xpath('//tr[contains(@class,"expand-child")]'):
        text = clean(row.text_content())
        match = re.search(r'Fight Card:\s*(.*?)\s*The winners? (?:were|was)\s*[:;]?\s*(.*)', text, re.I)
        if not match:
            continue
        prev = row.getprevious()
        cells = prev.xpath('./th|./td') if prev is not None else []
        label = clean(cells[1].text_content()) if len(cells) > 1 else ''
        episode = int(label) if label.isdigit() else None
        card = re.sub(r'\([^()]*\)', '', match.group(1))
        card = re.sub(r'#\d+\s+(?=[A-Z])', '', card)
        card = re.sub(r'\b(Main Event|Rumble|YouTube exclusives?|Discovery\+ exclusives?)\s*:', ';', card, flags=re.I)
        # Some pages use commas rather than semicolons before the main event.
        parts = re.split(r';', card)
        pairs = []
        for part in parts:
            part = re.sub(r'^\s*(?:and\s+)?', '', part).strip(' .,:–-')
            split = re.split(r'\s+vs\.?\s+', part, flags=re.I)
            if len(split) == 2:
                pairs.append([z.strip(' .,:–-') for z in split])
        for match_result in re.finditer(r'(?:^|[,;]|\band\b)\s*(.*?)\s*\(([^()]*)\)', match.group(2)):
            winner = re.sub(r'^and\s+', '', match_result.group(1).strip(' .,;:'), flags=re.I)
            outcome = method(match_result.group(2))
            hits = [pair for pair in pairs if key(winner) in [key(x) for x in pair]]
            if len(hits) != 1 or not outcome:
                skipped.append({'season': season, 'episode': episode, 'winner_text': winner, 'reason': 'ambiguous pairing or result'})
                continue
            pair = hits[0]
            loser = pair[1] if key(pair[0]) == key(winner) else pair[0]
            seconds = re.search(r'(\d+)\s*seconds?', match_result.group(2), re.I)
            rows.append({'season': season, 'episode': episode, 'winner': winner, 'loser': loser, 'method': outcome, 'ko_seconds': int(seconds.group(1)) if seconds and outcome == 'KO' else None, 'source_kind': 'episode fight card'})
    return rows, skipped


def candidates_from_tables(season):
    rows = []
    for table in pd.read_html(SOURCES / f'season_{season}.html'):
        if not {'Winner', 'Loser', 'Method', 'Episode'}.issubset(table.columns):
            continue
        # Forward-fill only episode labels, which Wikipedia uses with row spans.
        table['Episode'] = table['Episode'].ffill()
        for _, rec in table.iterrows():
            if pd.isna(rec['Winner']) or pd.isna(rec['Loser']) or pd.isna(rec['Method']):
                continue
            winner, loser = clean(rec['Winner']), clean(rec['Loser'])
            outcome = method(clean(rec['Method']))
            if not outcome or any(x in winner + loser for x in [',', ' vs.', ' & ', ' / ']):
                continue
            ep = re.match(r'\d+', clean(rec['Episode']))
            tm = re.fullmatch(r'(\d+):(\d\d)', clean(rec.get('Time', '')))
            rows.append({'season': season, 'episode': int(ep.group()) if ep else None, 'winner': winner, 'loser': loser, 'method': outcome, 'ko_seconds': int(tm.group(1))*60 + int(tm.group(2)) if tm and outcome == 'KO' else None, 'source_kind': 'result table'})
    return rows


all_rows, problems, coverage = [], [], {}
for season, year in YEARS.items():
    ps = profiles(year)
    card, skipped = candidates_from_cards(season)
    table = candidates_from_tables(season)
    problems.extend(skipped)
    # Use tables first where both representations contain a fight; retain repeated
    # matchups when they occur in different episodes.
    distinct = {}
    for rec in table + card:
        identity = (rec['episode'], key(rec['winner']), key(rec['loser']), rec['method'])
        if identity not in distinct:
            distinct[identity] = rec
        elif distinct[identity]['ko_seconds'] is None:
            distinct[identity]['ko_seconds'] = rec['ko_seconds']
    n_missing = n_unclassified = 0
    for rec in distinct.values():
        wp, lp = ps.get(key(rec['winner'])), ps.get(key(rec['loser']))
        if not wp or not lp:
            n_missing += 1
            problems.append({**rec, 'reason': 'no exact season-specific profile match'})
            continue
        if not wp['family'] or not lp['family']:
            n_unclassified += 1
            problems.append({**rec, 'winner_type': wp['type'], 'loser_type': lp['type'], 'reason': 'ambiguous or unclassified weapon'})
            continue
        all_rows.append({**rec, 'year': year, 'winner_type': wp['type'], 'winner_family': wp['family'], 'loser_type': lp['type'], 'loser_family': lp['family'], 'winner_profile': wp['url'], 'loser_profile': lp['url'], 'fight_source': f'https://en.wikipedia.org/wiki/BattleBots_season_{season}'})
    coverage[str(year)] = {'profiles':len(ps),'episode_card_candidates':len(card),'table_candidates':len(table),'distinct_candidates':len(distinct),'missing_profile':n_missing,'unclassified':n_unclassified,'included':len(distinct)-n_missing-n_unclassified,'unpaired_result_mentions':len(skipped)}

keys = list(all_rows[0]) if all_rows else []
with (OUT / 'multi_season_candidates.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=keys, lineterminator='\n'); w.writeheader(); w.writerows(all_rows)
(OUT / 'multi_season_audit.json').write_text(json.dumps({'coverage':coverage, 'needs_review':problems}, indent=2))
print(json.dumps(coverage, indent=2))

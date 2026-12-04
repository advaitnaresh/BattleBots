"""Normalize official profile observations into documented, deduplicated fight records."""
from collections import defaultdict
from pathlib import Path
import csv, json, re, unicodedata

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT/'data/official_profiles.json').read_text())
def key(s):
    value = re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', s).lower())
    return {'riperoni': 'ripperoni'}.get(value, value)
def family(t):
    t=t.lower()
    if any(x in t for x in ['combo','modular','lifter / vertical']): return 'Mixed / modular'
    if 'hammer saw' in t or 'hammersaw' in t: return 'Hammer saw'
    if 'horizontal' in t: return 'Horizontal spinner'
    if any(x in t for x in ['vertical','drum','egg beater','beater']): return 'Vertical spinner'
    if 'full body' in t: return 'Full-body spinner'
    if any(x in t for x in ['flipper','launcher']): return 'Flipper'
    if 'hammer' in t: return 'Hammer'
    if any(x in t for x in ['lifter','grappler','crusher','krusher']): return 'Control / crusher'
    if 'puncher' in t: return 'Puncher'
    return 'Other / unclassified'

profiles={key(p['name']):p for p in data['profiles']}
observations=defaultdict(list); excluded=[]
for p in data['profiles']:
    for f in p['fights']:
        names=re.split(r'\s+vs\.?\s+',f['matchup'],flags=re.I)
        match=re.match(r'(.+?)\s+by\s+(KO|JD)(?:\s+(.*))?$',f['result'],re.I)
        if len(names)!=2 or not match:
            excluded.append({'profile':p['name'],**f,'reason':'non-1v1 or unrecognized result'});continue
        ids=sorted(key(x) for x in names)
        if key(match.group(1)) not in ids:
            excluded.append({'profile':p['name'],**f,'reason':'winner name differs from matchup'});continue
        observations[(f['episode'],*ids)].append((p,f,names,match))

records=[]; conflicts=[]; excluded_fights=[]
for (ep,a,b),obs in sorted(observations.items()):
    winners={key(x[3].group(1)) for x in obs}; methods={x[3].group(2).upper() for x in obs}
    if len(winners)!=1 or len(methods)!=1:
        conflicts.append({'episode':ep,'names':[a,b],'observations':[x[1] for x in obs]});continue
    p,f,names,m=obs[0]; winner=m.group(1).strip(); loser=next(n.strip() for n in names if key(n)!=key(winner))
    t=(m.group(3) or '').strip(); tm=re.fullmatch(r'(?:(\d+)m)?(?:(\d+)s)?',t)
    seconds=(int(tm.group(1) or 0)*60+int(tm.group(2) or 0)) if t and tm else None
    wp,lp=profiles.get(key(winner)),profiles.get(key(loser))
    if any(profile and family(profile['type']) == 'Other / unclassified' for profile in (wp,lp)):
        excluded_fights.append({'episode':int(ep),'winner':winner,'loser':loser,'reason':'unclassified weapon family'})
        continue
    records.append({'episode':int(ep),'stage':'Championship bracket' if int(ep)>=716 else 'Fight night',
      'winner':winner,'loser':loser,'winner_type':wp['type'] if wp else 'Unknown',
      'loser_type':lp['type'] if lp else 'Unknown','winner_family':family(wp['type']) if wp else 'Unknown',
      'loser_family':family(lp['type']) if lp else 'Unknown','method':m.group(2).upper(),'ko_seconds':seconds if m.group(2).upper()=='KO' else None,
      'source_urls':' | '.join(sorted({x[0]['url'] for x in obs})),'source_count':len(obs)})
with (ROOT/'data/fights.csv').open('w',newline='') as out:
    writer=csv.DictWriter(out,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)
audit={'profile_count':len(profiles),'input_observations':sum(len(p['fights']) for p in data['profiles']),
       'included_fights':len(records),'duplicate_observations':sum(len(x)-1 for x in observations.values()),
       'excluded_observations':excluded,'excluded_fights':excluded_fights,'conflicting_fights':conflicts,'unknown_weapon_fights':sum(r['winner_family']=='Unknown' or r['loser_family']=='Unknown' for r in records),
       'missing_ko_times':sum(r['method']=='KO' and r['ko_seconds'] is None for r in records),
       'scope':'Profiles retrieved via search index; episodes 701–719 only. Coverage may be incomplete. Final bracket begins after episode 715; verify exceptional episodes against the official bracket.'}
(ROOT/'data/audit.json').write_text(json.dumps(audit,indent=2))
print(json.dumps({k:v for k,v in audit.items() if not isinstance(v,list)},indent=2))

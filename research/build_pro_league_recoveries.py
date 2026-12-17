"""Build a reviewed 2026 results file from public KLVSH fighter-page snapshots.

The cards and HTML snapshots are inputs, not distributed dependencies of the
dashboard; the reviewed JSON records preserve the supporting source links.
"""
import csv
import json
import re
from pathlib import Path
from bs4 import BeautifulSoup

root = Path(__file__).resolve().parents[1]
cards = json.loads(Path('/private/tmp/proleague_cards.json').read_text(encoding='utf-8-sig'))
def norm(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())
def slug(name):
    return {'JackPot':'jackpot','DeathRoll':'death-roll','Terrortops':'terrortops',
            'MadCatter':'madcatter','HUGE':'huge','HyperShock':'hypershock',
            'The Twins':'the-twins','End Game':'end-game','Golden Fury':'golden-fury',
            'Witch Doctor':'witch-doctor'}.get(name, re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-'))

weapons = {}
for card in cards:
    name = card['bot']
    kind = card['primaryType']
    if kind in ('Drum spinner', 'Vertical spinner'):
        group = 'Vertical spinner'
    elif kind in ('Horizontal spinner', 'Undercutter'):
        group = 'Horizontal spinner'
    elif kind == 'Saw':
        group = 'Hammer saw'
    else:
        raise ValueError((name, kind))
    weapons[norm(name)] = (card['weapons'], group)
weapons['calypso'] = ('Undercutter spinner', 'Horizontal spinner')

observations = {}
for name in [c['bot'] for c in cards] + ['Calypso']:
    path = Path('/private/tmp/klvsh_2026') / (slug(name) + '.html')
    soup = BeautifulSoup(path.read_text(), 'html.parser')
    for li in soup.select('li[data-outcome]'):
        link = li.select_one('a[href^="/en/fighters/"]')
        if not link or 'battlebots--2026' not in li.get('id', '') or li['data-outcome'] not in ('win','loss'):
            continue
        opponent = link.get_text(' ', strip=True)
        winner = name if li['data-outcome'] == 'win' else opponent
        key = frozenset((norm(name), norm(opponent)))
        observations.setdefault(key, []).append((norm(winner), 'https://klvsh.com/en/fighters/' + slug(name)))

archive = 'https://chromefight.com/tournaments/battlebots-pro-league-2026/'
footage = 'https://www.youtube.com/watch?v=PuSRBK444WY'
final = 'https://www.youtube.com/watch?v=UU6Xy0NsPY8'
third = 'https://pod.wave.co/podcast/outside-of-the-box/battlebots-pro-league-ep-14-17-recap-on-outside-of-the-box'
group_recap = 'https://forums.giantitp.com/archive/index.php/t-720986.html'
late_recap = 'https://pod.wave.co/podcast/outside-of-the-box/battlebots-pro-league-ep-11-13-recap-on-outside-of-the-box'
fan_recap = 'https://www.reddit.com/r/battlebots/comments/1wcvtfw/this_was_the_worst_pro_league_episode/'
# Only methods explicitly described in a source are assigned. The official
# knockout highlight reel alone is not enough: Orbitron/Manta ended in a
# judges' decision after a double knockout.
methods = {
    frozenset(('witchdoctor','orbitron')): ('Tapout', 'https://forums.giantitp.com/showsinglepost.php?p=26440612&postcount=10'),
    frozenset(('ribbot','witchdoctor')): ('KO', 'https://forums.giantitp.com/showsinglepost.php?p=26447629&postcount=16'),
    frozenset(('skorpios','valkyrie')): ('KO', 'https://forums.giantitp.com/showsinglepost.php?p=26463336&postcount=39'),
    frozenset(('endgame','deathroll')): ('JD', 'https://forums.giantitp.com/showsinglepost.php?p=26464960&postcount=40'),
    frozenset(('thetwins','manta')): ('KO', 'https://forums.giantitp.com/showthread.php?720986-Battlebots-Pro-League=&p=26478758'),
    frozenset(('witchdoctor','minotaur')): ('KO', 'https://forums.giantitp.com/showsinglepost.php?p=26478758&postcount=51'),
    frozenset(('minotaur','manta')): ('JD', 'https://forums.giantitp.com/showsinglepost.php?p=26480490&postcount=57'),
    frozenset(('thetwins','witchdoctor')): ('JD', 'https://forums.giantitp.com/showsinglepost.php?p=26480490&postcount=57'),
    frozenset(('goldenfury','deathroll')): ('JD', 'https://forums.giantitp.com/showsinglepost.php?p=26441504&postcount=12'),
    frozenset(('malice','endgame')): ('KO', 'https://battlebotsglobe.com/robots/end-game/'),
    frozenset(('manta','skorpios')): ('KO', group_recap),
    frozenset(('madcatter','tombstone')): ('KO', 'https://battlebotsglobe.com/robots/madcatter/'),
    frozenset(('copperhead','jackpot')): ('Tapout', 'https://forums.giantitp.com/showthread.php?720986-Battlebots-Pro-League=&p=26447753'),
    frozenset(('terrortops','valkyrie')): ('KO', 'https://forums.giantitp.com/showsinglepost.php?p=26437673&postcount=7'),
    frozenset(('switchback','ribbot')): ('Tapout', 'https://forums.giantitp.com/showsinglepost.php?p=26437673&postcount=7'),
    frozenset(('magnitude','disarray')): ('KO', 'https://forums.giantitp.com/showsinglepost.php?p=26437673&postcount=7'),
    frozenset(('minotaur','bloodsport')): ('KO', group_recap),
    frozenset(('thetwins','cobalt')): ('KO', 'https://forums.giantitp.com/showsinglepost.php?p=26447086&postcount=15'),
    frozenset(('cobalt','copperhead')): ('JD', group_recap),
    frozenset(('bloodsport','hypershock')): ('Tapout', 'https://forums.spacebattles.com/threads/battlebots-revival.327090/page-42'),
    frozenset(('minotaur','huge')): ('JD', 'https://www.reddit.com/r/battlebots/comments/1vhcbhc/the_road_to_the_finals_gets_crowded_battlebots/'),
    frozenset(('malice','deathroll')): ('KO', 'https://www.reddit.com/r/battlebots/comments/1vhcbhc/the_road_to_the_finals_gets_crowded_battlebots/'),
    frozenset(('manta','valkyrie')): ('Tapout', 'https://forums.giantitp.com/showsinglepost.php?p=26450478&postcount=22'),
    frozenset(('goldenfury','endgame')): ('KO', 'https://forums.giantitp.com/showthread.php?720986-Battlebots-Pro-League=&p=26447753'),
    frozenset(('terrortops','skorpios')): ('Tapout', group_recap),
    frozenset(('orbitron','switchback')): ('Tapout', group_recap),
    frozenset(('thetwins','jackpot')): ('KO', group_recap),
    frozenset(('manta','terrortops')): ('KO', group_recap),
    frozenset(('cobalt','jackpot')): ('JD', 'https://forums.giantitp.com/showthread.php?720986-Battlebots-Pro-League=&p=26478758'),
    frozenset(('madcatter','disarray')): ('KO', 'https://forums.giantitp.com/showthread.php?720986-Battlebots-Pro-League=&p=26475142'),
    frozenset(('orbitron','ribbot')): ('Tapout', late_recap),
    frozenset(('minotaur','terrortops')): ('JD', group_recap),
    frozenset(('goldenfury','thetwins')): ('JD', third),
    frozenset(('orbitron','manta')): ('JD', third),
    frozenset(('madcatter','witchdoctor')): ('JD', third),
    frozenset(('madcatter','magnitude')): ('JD', fan_recap),
    frozenset(('copperhead','thetwins')): ('JD', fan_recap),
    frozenset(('calypso','magnitude')): ('KO', group_recap),
    frozenset(('calypso','disarray')): ('Tapout', 'https://forums.spacebattles.com/threads/battlebots-revival.327090/page-42'),
    frozenset(('goldenfury','malice')): ('KO', 'https://www.youtube.com/watch?v=J5HrxRqwXHE&t=1153s'),
    frozenset(('bloodsport','huge')): ('KO', group_recap),
    frozenset(('huge','hypershock')): ('KO', group_recap),
    frozenset(('witchdoctor','switchback')): ('KO', group_recap),
    frozenset(('minotaur','hypershock')): ('KO', late_recap),
}
with (root / 'research/pro_league_2026_candidates.csv').open(newline='') as f:
    candidates = list(csv.DictReader(f))
out = []
for c in candidates:
    a,b = c['robot_a'],c['robot_b']
    key = frozenset((norm(a),norm(b)))
    obs = observations.get(key, [])
    named = {x for x,_ in obs}
    if c['reported_winner']:
        named.add(norm(c['reported_winner']))
    sources = [archive, footage] + [u for _,u in obs]
    sources.append('https://github.com/katnyeung/battlebots-2026-report')
    if 'calypso' in key: sources.append('https://battlebotsglobe.com/robots/calypso/')
    if key == frozenset(('witchdoctor','thetwins')):
        named.add('thetwins'); sources.append(final)
    if key == frozenset(('manta','minotaur')):
        named.add('minotaur'); sources.append(third)
    assert len(named) == 1, (a,b,obs,named)
    winner = a if norm(a) in named else b
    loser = b if winner == a else a
    wt,wf = weapons[norm(winner)]
    lt,lf = weapons[norm(loser)]
    if key == frozenset(('minotaur','hypershock')):
        # The team substituted Crusher Shock specifically for this fight.
        if norm(winner) == 'hypershock': wt,wf = 'Piercing grappler (Crusher Shock)', 'Control / crusher'
        else: lt,lf = 'Piercing grappler (Crusher Shock)', 'Control / crusher'
        sources.append(late_recap)
    method, method_source = methods.get(key, ('Unknown', None))
    if method_source: sources.append(method_source)
    episode = int(c['episode_as_reported'])-100
    out.append(dict(episode=episode, stage=('Pro League playoffs' if episode>=14 else 'Pro League group'),
                    winner=winner, loser=loser, winner_type=wt, loser_type=lt,
                    winner_family=wf, loser_family=lf, method=method,
                    sources=list(dict.fromkeys(sources))))
assert len(out)==44 and len({frozenset((norm(r['winner']),norm(r['loser']))) for r in out})==44
(root / 'data/pro_league_2026_recoveries.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
print('Saved',len(out),'records; unknown methods:',sum(r['method']=='Unknown' for r in out))

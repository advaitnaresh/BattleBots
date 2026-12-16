"""Inside the BattleBox: a source-linked, exploratory BattleBots atlas."""
from functools import lru_cache
import gzip
import json
from pathlib import Path
from urllib.parse import urlencode
from dash import ALL, Dash, Input, Output, State, clientside_callback, ctx, dcc, html
from flask import Response, request
import pandas as pd
import plotly.graph_objects as go
from robot_schematic import (
    FAMILY_ORDER,
    MODEL_INFO,
    ROBOT_ARCHETYPES,
    VARIANT_OPTIONS,
    build_lab_scene,
    resolve_archetype,
)

ROOT = Path(__file__).resolve().parent
df = pd.read_csv(ROOT / 'data/fights.csv')
audit = json.loads((ROOT / 'data/audit.json').read_text())
ORANGE = '#ff9d32'
BLUE = '#58a9dc'
GRAY = '#b6c3cf'
BG = '#101723'
INK = '#f2f5f7'
families = sorted((set(df.winner_family) | set(df.loser_family)) - {'Unknown'})


def layout(fig, height=340):
    fig.update_layout(
        height=height,
        margin=dict(l=65, r=20, t=22, b=60),
        paper_bgcolor=BG,
        plot_bgcolor=BG,
        font=dict(family='Arial', color=INK, size=12),
        hoverlabel=dict(bgcolor='#29374b', font_color='white'),
        legend=dict(orientation='h', y=1.12),
        uirevision='battlebots',
    )
    fig.update_xaxes(gridcolor='#334155', zerolinecolor='#556170')
    fig.update_yaxes(gridcolor='#334155', zerolinecolor='#556170')
    return fig


def calculate(data):
    appearances = pd.concat(
        [
            data[['winner', 'winner_family']].rename(columns={'winner': 'robot', 'winner_family': 'family'}).assign(win=1),
            data[['loser', 'loser_family']].rename(columns={'loser': 'robot', 'loser_family': 'family'}).assign(win=0),
        ],
        ignore_index=True,
    )
    # Unknown is missing information, not a weapon family. Retain each fight
    # in the explorer and count the known opponent's appearance.
    appearances = appearances[appearances.family != 'Unknown']
    stats = appearances.groupby('family', dropna=False).agg(fights=('win', 'size'), wins=('win', 'sum')).reset_index()
    stats['rate'] = stats.wins / stats.fights * 100
    return stats.sort_values('fights', ascending=True)


def family_evidence(stage, fam, year='all'):
    """Compute live descriptive stats for a weapon family under the selected stage."""
    base = df if stage == 'all' else df[df.stage == stage]
    if year != 'all':
        base = base[base.year == int(year)]
    appearances = pd.concat(
        [
            base[['winner', 'winner_family', 'method', 'ko_seconds']].rename(columns={'winner': 'robot', 'winner_family': 'family'}).assign(win=1),
            base[['loser', 'loser_family', 'method', 'ko_seconds']].rename(columns={'loser': 'robot', 'loser_family': 'family'}).assign(win=0),
        ],
        ignore_index=True,
    )
    sub = appearances[appearances.family == fam]
    n_app = int(len(sub))
    n_win = int(sub.win.sum()) if n_app else 0
    win_rate = (n_win / n_app * 100.0) if n_app else 0.0
    wins_df = base[base.winner_family == fam]
    ko_wins = int((wins_df.method == 'KO').sum()) if len(wins_df) else 0
    ko_share = (ko_wins / len(wins_df) * 100.0) if len(wins_df) else 0.0
    ko_times = wins_df.loc[(wins_df.method == 'KO') & wins_df.ko_seconds.notna(), 'ko_seconds']
    med_ko = f'{int(round(ko_times.median()))}s' if len(ko_times) else '—'
    return {
        'appearances': n_app,
        'wins': n_win,
        'win_rate': f'{win_rate:.1f}%',
        'ko_share': f'{ko_share:.0f}%',
        'median_ko': med_ko,
        'bots': int(sub.robot.nunique()) if n_app else 0,
    }


@lru_cache(maxsize=32)
def _lab_payload_bytes(family, variant):
    raw = json.dumps(build_lab_scene(family, variant), separators=(',', ':')).encode('utf-8')
    return raw, gzip.compress(raw, compresslevel=6)


app = Dash(__name__)
server = app.server  # WSGI entry point for a hosted Python web service.
app.title = 'Inside the BattleBox'


@app.server.route('/api/lab-model')
def api_lab_model():
    fam = request.args.get('family') or None
    var = request.args.get('variant') or None
    canon_fam, canon_var = resolve_archetype(fam, var)
    raw, gz = _lab_payload_bytes(canon_fam, canon_var)
    if 'gzip' in request.headers.get('Accept-Encoding', ''):
        return Response(
            gz,
            mimetype='application/json',
            headers={'Content-Encoding': 'gzip', 'Cache-Control': 'public, max-age=3600'},
        )
    return Response(raw, mimetype='application/json', headers={'Cache-Control': 'public, max-age=3600'})


app.layout = html.Div(
    className='page',
    children=[
        html.Header(
            [
                html.Div(
                    [
                        html.Div('A VISUAL EXPLORATION  /  BATTLEBOTS', className='eyebrow'),
                        html.H1(['INSIDE THE', html.Br(), 'BATTLEBOX']),
                        html.P('Robot designs. Real fights. One big question.'),
                        html.A('Explore the fights  ↓', href='#explore', className='hero-link'),
                    ]
                )
            ],
            className='hero',
        ),
        html.Div(
            [
                html.Div('THE QUESTION', className='eyebrow'),
                html.H2('Which weapon designs win and score knockouts most often?'),
                html.P('Follow the evidence from broad weapon families to the distinctive designs hidden within them.'),
                html.P('A partial multi-season compilation. Rates describe recorded robot appearances; they do not establish that a weapon causes a victory.', className='notice'),
            ],
            className='question',
            id='explore',
        ),
        html.Div(
            [
                html.Label([
                    'Season',
                    dcc.Dropdown(id='year', options=[{'label': 'All included seasons', 'value': 'all'}] + [
                        {'label': '2021–22' if y == 2021 else str(y), 'value': str(y)}
                        for y in sorted(df.year.unique())], value='all', clearable=False),
                ]),
                html.Label(
                    [
                        'Stage',
                        dcc.Dropdown(
                            id='stage',
                            options=[
                                {'label': 'All recorded fights', 'value': 'all'},
                                {'label': 'Fight night', 'value': 'Fight night'},
                                {'label': 'Championship bracket', 'value': 'Championship bracket'},
                                {'label': 'Stage not verified', 'value': 'Stage not verified'},
                            ],
                            value='all',
                            clearable=False,
                        ),
                    ]
                ),
                html.Label(
                    [
                        'Weapon family',
                        dcc.Dropdown(
                            id='family',
                            options=[{'label': x, 'value': x} for x in families],
                            value=None,
                            placeholder='All families',
                        ),
                    ]
                ),
                html.Label(
                    [
                        'Robot',
                        dcc.Dropdown(
                            id='robot',
                            options=[{'label': x, 'value': x} for x in sorted(set(df.winner) | set(df.loser))],
                            value=None,
                            placeholder='All robots',
                        ),
                    ]
                ),
                html.Button('Clear selection', id='clear', n_clicks=0),
            ],
            className='filters',
        ),
        html.Div(id='status', className='status', role='status'),
        html.Div(id='metrics', className='metrics'),
        html.Section(
            [
                html.Div(
                    [
                        html.Div('DESIGN SPOTLIGHT', className='eyebrow'),
                        html.H2('Every weapon has a story.'),
                        html.P(
                            'A family label helps reveal patterns, but it can hide the details that make each machine unique. Select a weapon family below, then explore the original profile descriptions in the variant view.'
                        ),
                        html.A('Jump to weapon variants  ↓', href='#variant-section', className='text-link'),
                    ]
                ),
                html.Img(src='/assets/weapon_lineup.png', alt='Illustrative render of different combat robot weapon designs'),
            ],
            className='spotlight',
        ),
        html.Section(
            className='design-lab',
            children=[
                dcc.Store(id='lab-variant', data=None),
                dcc.Store(id='lab-state', data=None),
                dcc.Store(id='lab-js-ack', data=None),
                html.Div(
                    className='lab-copy',
                    children=[
                        html.Div('INTERACTIVE DESIGN', className='eyebrow'),
                        html.H2('Get to know the weapons.'),
                        html.P(
                            'Select any weapon family to inspect an interactive 3D CAD schematic and filter the fight views below. Hover parts to inspect mechanics or toggle Explode to reveal internal drive assemblies.'
                        ),
                        html.Div(
                            className='weapon-buttons',
                            children=[
                                html.Button(
                                    label,
                                    id={'type': 'lab-family-btn', 'family': label},
                                    n_clicks=0,
                                    className='weapon-button',
                                    **{'aria-pressed': 'false'},
                                )
                                for label in FAMILY_ORDER
                            ],
                        ),
                        html.Div(id='lab-variants-row', className='lab-variants-row'),
                        html.Div(id='model-description', className='model-description', role='status'),
                        html.P(
                            'Schematics illustrate shared mechanical principles; they are not measured CAD replicas or physics simulations.',
                            className='model-note',
                        ),
                    ],
                ),
                html.Div(
                    className='model-stage',
                    id='lab-viewport-wrap',
                    children=[
                        html.Div(
                            className='lab-hud-top',
                            children=[
                                html.Div(id='lab-stage-badge', className='lab-stage-badge'),
                                html.Div(
                                    className='lab-cam-group',
                                    children=[
                                        html.Button('3/4', type='button', className='lab-hud-btn', **{'data-lab-action': 'cam-34'}),
                                        html.Button('Front', type='button', className='lab-hud-btn', **{'data-lab-action': 'cam-front'}),
                                        html.Button('Side', type='button', className='lab-hud-btn', **{'data-lab-action': 'cam-side'}),
                                        html.Button('Top', type='button', className='lab-hud-btn', **{'data-lab-action': 'cam-top'}),
                                        html.Button('Reset', type='button', className='lab-hud-btn', **{'data-lab-action': 'cam-reset'}),
                                    ],
                                ),
                            ],
                        ),
                        html.Canvas(id='lab-webgl-canvas', className='lab-canvas'),
                        html.Div(id='lab-annotations', className='lab-annotations'),
                        html.Div(id='lab-part-popover', className='lab-part-popover'),
                        html.Div(
                            id='lab-fallback',
                            className='lab-fallback',
                            hidden=True,
                            children='Interactive WebGL2 view is unavailable in this browser. Select any weapon family on the left to read its mechanical breakdown.',
                        ),
                        html.Div(
                            className='lab-hud-bottom',
                            children=[
                                html.Div(
                                    className='lab-toolbar',
                                    children=[
                                        html.Button('⏸ Pause', type='button', className='lab-hud-btn', **{'data-lab-action': 'toggle-anim', 'aria-pressed': 'true'}),
                                        html.Button('⟳ Fire', type='button', className='lab-hud-btn', title='Trigger one actuation burst when paused', **{'data-lab-action': 'fire-weapon'}),
                                        html.Button('Explode', type='button', className='lab-hud-btn', **{'data-lab-action': 'toggle-explode', 'aria-pressed': 'false'}),
                                        html.Button('Labels', type='button', className='lab-hud-btn', **{'data-lab-action': 'toggle-labels', 'aria-pressed': 'true'}),
                                        html.Button('CAD Edges', type='button', className='lab-hud-btn', **{'data-lab-action': 'toggle-edges', 'aria-pressed': 'true'}),
                                    ],
                                ),
                                html.Div('DRAG TO ORBIT · SCROLL TO ZOOM · CLICK PART TO PIN', className='model-hint'),
                            ],
                        ),
                    ],
                ),
            ],
        ),
        html.Div(
            [
                html.Section(
                    [
                        html.H2('01  ·  Weapon family outcomes'),
                        html.P('Wins ÷ robot appearances; labels show n; hover for wins. Select a bar to filter other views. Small n means less stable rates.'),
                        dcc.Graph(id='rates', config={'displayModeBar': False}),
                    ],
                    className='card',
                ),
                html.Section(
                    [
                        html.H2('02  ·  Knockout rate'),
                        html.P('KO wins ÷ robot appearances, with counts shown. Compare rates only with their sample sizes in mind.'),
                        dcc.Graph(id='outcomes', config={'displayModeBar': False}),
                    ],
                    className='card',
                ),
                html.Section(
                    [
                        html.H2('03  ·  Weapon matchup matrix'),
                        html.P(
                            'Row: winner family · column: opponent family. Ø means no recorded matchup; 0 means they fought, but the row family did not win. Unknown weapons excluded.'
                        ),
                        dcc.Graph(id='matrix', config={'displayModeBar': False}),
                    ],
                    className='card full',
                ),
                html.Section(
                    [
                        html.H2('04  ·  Inside the weapon families'),
                        html.P(
                            'Original profile descriptions are preserved here. Bars show appearance counts—not wins. Select a family above to reveal its variants; hover for the number of robots and recorded wins.'
                        ),
                        dcc.Graph(id='variants', config={'displayModeBar': False}),
                    ],
                    className='card full',
                    id='variant-section',
                ),
                html.Section(
                    [
                        html.H2('05  ·  Knockout timing'),
                        html.P('Each dot is one recorded knockout; hover for competitors and elapsed time.'),
                        dcc.Graph(id='times', config={'displayModeBar': False}),
                    ],
                    className='card full',
                ),
                html.Section(
                    [
                        html.H2('06  ·  Fight explorer'),
                        html.P('Explore recorded results, original weapon descriptions, and links to source profiles.'),
                        html.Div(id='table', className='table-wrap'),
                    ],
                    className='card full',
                ),
            ],
            className='grid',
        ),
        html.Footer(
            [
                'Data: ',
                html.A('BattleBots season profiles', href='https://battlebots.com/robots/', target='_blank'),
                ' and linked season results. Coverage and classifications vary by season.',
            ]
        ),
    ],
)


@app.callback(
    Output('family', 'value'),
    Output('robot', 'value'),
    Input('rates', 'clickData'),
    Input('clear', 'n_clicks'),
    Input({'type': 'lab-family-btn', 'family': ALL}, 'n_clicks'),
    prevent_initial_call=True,
)
def select_family(click, clear, family_clicks):
    tid = ctx.triggered_id
    if tid == 'clear':
        return None, None
    if isinstance(tid, dict) and tid.get('type') == 'lab-family-btn':
        if not ctx.triggered or not ctx.triggered[0].get('value'):
            return None, None
        return tid['family'], None
    return (click['points'][0]['customdata'][0], None) if click else (None, None)


@app.callback(
    Output('lab-variant', 'data'),
    Input('family', 'value'),
    Input('robot', 'value'),
    Input({'type': 'lab-variant-btn', 'variant': ALL}, 'n_clicks'),
    prevent_initial_call=True,
)
def select_variant(family, robot, variant_clicks):
    tid = ctx.triggered_id
    if isinstance(tid, dict) and tid.get('type') == 'lab-variant-btn':
        if ctx.triggered and ctx.triggered[0].get('value'):
            return tid['variant']
    return None


@app.callback(
    Output('lab-state', 'data'),
    Output('lab-variants-row', 'children'),
    Output('model-description', 'children'),
    Output('lab-stage-badge', 'children'),
    Output({'type': 'lab-family-btn', 'family': ALL}, 'aria-pressed'),
    Input('stage', 'value'),
    Input('year', 'value'),
    Input('family', 'value'),
    Input('robot', 'value'),
    Input('lab-variant', 'data'),
    State({'type': 'lab-family-btn', 'family': ALL}, 'id'),
)
def update_lab(stage, year, family, robot, variant_override, btn_ids):
    active_fam, active_var = resolve_archetype(family, variant_override, robot)
    pressed = ['true' if family == bid['family'] else 'false' for bid in btn_ids]

    opts = VARIANT_OPTIONS.get(active_fam, [])
    variant_children = []
    if len(opts) > 1:
        variant_children = [
            html.Span('Architecture:', className='lab-variant-label'),
            *[
                html.Button(
                    opt['label'],
                    id={'type': 'lab-variant-btn', 'variant': opt['id']},
                    n_clicks=0,
                    className='lab-variant-pill',
                    **{'aria-pressed': 'true' if opt['id'] == active_var else 'false'},
                )
                for opt in opts
            ],
        ]
    elif len(opts) == 1:
        variant_children = [
            html.Span('Architecture:', className='lab-variant-label'),
            html.Span(opts[0]['label'], className='lab-variant-static'),
        ]

    scene_url = '/api/lab-model?' + urlencode({'family': active_fam, 'variant': active_var})

    if active_fam == 'Unknown':
        badge_text = 'UNKNOWN PROFILE · NO SCHEMATIC'
        kicker = 'MISSING PROFILE DATA'
        title = 'Unknown weapon family'
        summary = 'Two competitors in the extracted dataset (Captain Shrederator and Death Roll) lacked retrievable profile pages, so no specific weapon geometry is assumed.'
        examples_text = 'Captain Shrederator, Death Roll'
    else:
        opt = next(o for o in opts if o['id'] == active_var)
        badge_text = f'{active_fam.upper()}  ·  {opt["label"].upper()}'
        if robot and robot in ROBOT_ARCHETYPES and (not family or family == ROBOT_ARCHETYPES[robot][0]):
            kicker = f'MATCHING ARCHETYPE · {robot.upper()}'
        elif family:
            kicker = 'ACTIVE FAMILY FILTER'
        else:
            kicker = 'FEATURED EXAMPLE · SELECT A FAMILY TO FILTER'
        title = f'{active_fam} — {opt["label"]}'
        summary = opt['summary']
        examples_text = opt['examples']

    ev = family_evidence(stage, active_fam, year)
    desc_children = [
        html.Div(kicker, className='lab-desc-kicker'),
        html.Strong(title),
        html.P(summary),
        html.Div(
            className='lab-evidence',
            children=[
                html.Div([html.Span('Win rate'), html.Strong(f'{ev["win_rate"]} ({ev["wins"]}/{ev["appearances"]})')]),
                html.Div([html.Span('KO share of wins'), html.Strong(ev['ko_share'])]),
                html.Div([html.Span('Median KO'), html.Strong(ev['median_ko'])]),
                html.Div([html.Span('Example robots'), html.Strong(examples_text)]),
            ],
        ),
    ]

    state_payload = {
        'family': active_fam,
        'variant': active_var,
        'modelUrl': scene_url,
    }
    return state_payload, variant_children, desc_children, badge_text, pressed


clientside_callback(
    """
    function(state) {
        if (window.BattleBoxLab && state) {
            window.BattleBoxLab.update(state);
        }
        return window.dash_clientside.no_update;
    }
    """,
    Output('lab-js-ack', 'data'),
    Input('lab-state', 'data'),
)


@app.callback(
    Output('rates', 'figure'),
    Output('outcomes', 'figure'),
    Output('matrix', 'figure'),
    Output('variants', 'figure'),
    Output('times', 'figure'),
    Output('table', 'children'),
    Output('status', 'children'),
    Output('metrics', 'children'),
    Input('stage', 'value'),
    Input('year', 'value'),
    Input('family', 'value'),
    Input('robot', 'value'),
)
def update(stage, year, family, robot):
    base = df if stage == 'all' else df[df.stage == stage]
    if year != 'all':
        base = base[base.year == int(year)]
    if robot:
        base = base[(base.winner == robot) | (base.loser == robot)]
    stats = calculate(base)
    fig = go.Figure(
        go.Bar(
            x=stats.rate,
            y=stats.family,
            orientation='h',
            marker_color=[ORANGE if f == family else '#738499' for f in stats.family],
            text=[f'{r:.1f}%  (n={n})' for r, w, n in zip(stats.rate, stats.wins, stats.fights)],
            textposition='outside',
            cliponaxis=False,
            customdata=stats[['family', 'wins', 'fights']],
            hovertemplate='%{customdata[0]}<br>Wins: %{customdata[1]} / %{customdata[2]}<br>Win rate: %{x:.1f}%<extra></extra>',
        )
    )
    fig.update_xaxes(range=[0, 115], title='Win rate (%)')
    layout(fig, max(360, 35 * len(stats) + 90))
    fig.update_layout(margin=dict(l=150, r=35, t=22, b=60))

    selected = base if not family else base[(base.winner_family == family) | (base.loser_family == family)]
    # The family comparison is computed from the same base as the win-rate view;
    # selecting a family highlights it without hiding its peers.
    ko_wins = base[base.method == 'KO'].groupby('winner_family').size()
    values = stats.copy()
    values['ko'] = values.family.map(ko_wins).fillna(0).astype(int)
    values['ko_rate'] = values.ko / values.fights * 100
    bars = go.Figure(go.Bar(
        x=values.ko_rate, y=values.family, orientation='h',
        marker_color=[ORANGE if f == family else BLUE for f in values.family],
        text=[f'{rate:.1f}%  (n={n})' for rate,k,n in zip(values.ko_rate,values.ko,values.fights)],
        textposition='outside', cliponaxis=False, customdata=values[['ko','fights']],
        hovertemplate='%{y}<br>KO wins: %{customdata[0]} / %{customdata[1]} appearances<br>KO rate: %{x:.1f}%<extra></extra>'
    ))
    bars.update_xaxes(range=[0,115],title='Knockout wins per appearance (%)')
    layout(bars, max(360,35*len(stats)+90))
    bars.update_layout(margin=dict(l=150,r=35,t=22,b=60))
    names = sorted((set(selected.winner_family) | set(selected.loser_family)) - {'Unknown'})
    subset = selected[selected.winner_family.isin(names) & selected.loser_family.isin(names)]
    cross = pd.crosstab(subset.winner_family, subset.loser_family).reindex(index=names, columns=names, fill_value=0)
    totals = cross.add(cross.T)
    for name in names:
        totals.loc[name, name] = cross.loc[name, name]
    matrix = go.Figure(
        go.Heatmap(
            z=cross.values,
            x=names,
            y=names,
            colorscale=[[0, '#25354b'], [0.35, '#bc8c4d'], [1, '#ffe1a6']],
            text=[['' if totals.loc[row,col] == 0 else str(cross.loc[row,col]) for col in names] for row in names],
            texttemplate='%{text}',
            customdata=totals.values,
            hovertemplate='Winner: %{y}<br>Opponent: %{x}<br>Recorded wins: %{z}<br>Recorded matchup fights: %{customdata}<extra></extra>',
            colorbar=dict(title='Wins'),
        )
    )
    matrix.add_trace(go.Heatmap(
        z=[[1 if totals.loc[row,col] == 0 else None for col in names] for row in names],
        x=names, y=names, colorscale=[[0, '#526274'], [1, '#526274']],
        showscale=False, text=[['Ø' if totals.loc[row,col] == 0 else '' for col in names] for row in names],
        texttemplate='%{text}', hovertemplate='No recorded matchup<extra></extra>',
    ))
    matrix.update_xaxes(title='Opponent weapon family', tickangle=-35)
    matrix.update_yaxes(title='Winning weapon family')
    layout(matrix, 560)
    matrix.update_layout(margin=dict(l=165, r=45, t=22, b=145))

    appearances = pd.concat(
        [
            selected[['winner', 'winner_type', 'winner_family']].set_axis(['robot', 'description', 'family'], axis=1).assign(win=1),
            selected[['loser', 'loser_type', 'loser_family']].set_axis(['robot', 'description', 'family'], axis=1).assign(win=0),
        ],
        ignore_index=True,
    )
    if family:
        appearances = appearances[appearances.family == family]
    appearances = appearances[appearances.description != 'Unknown']
    variants = (
        appearances.groupby('description')
        .agg(appearances=('win', 'size'), wins=('win', 'sum'), robots=('robot', 'nunique'))
        .sort_values('appearances', ascending=False)
        .head(12)
        .sort_values('appearances')
    )
    variant_fig = go.Figure(
        go.Bar(
            x=variants.appearances,
            y=variants.index,
            orientation='h',
            marker_color=BLUE,
            text=variants.appearances,
            textposition='outside',
            cliponaxis=False,
            customdata=variants[['wins', 'robots']],
            hovertemplate='%{y}<br>Appearances: %{x}<br>Wins: %{customdata[0]}<br>Distinct robots: %{customdata[1]}<extra></extra>',
        )
    )
    layout(variant_fig, max(300, 34 * len(variants) + 100))
    variant_fig.update_layout(margin=dict(l=230, r=50, t=22, b=60))
    variant_fig.update_xaxes(title='Robot appearances', rangemode='tozero')

    ko = selected[(selected.method == 'KO') & selected.ko_seconds.notna()]
    dots = go.Figure(
        go.Scatter(
            x=ko.ko_seconds,
            y=ko.winner_family,
            mode='markers',
            marker=dict(color=ORANGE, size=10, line=dict(color='white', width=1)),
            customdata=ko[['winner', 'loser', 'episode']],
            hovertemplate='%{customdata[0]} defeated %{customdata[1]}<br>Episode %{customdata[2]}<br>KO: %{x} seconds<extra></extra>',
        )
    )
    dots.update_xaxes(title='Elapsed time (seconds)', rangemode='tozero')
    layout(dots, 340)
    dots.update_layout(margin=dict(l=150, r=20, t=22, b=60))

    rows = [html.Tr([html.Th(x) for x in ['Season', 'Episode', 'Winner', 'Winner weapon', 'Loser', 'Loser weapon', 'Result', 'Source']])]
    for _, r in selected.sort_values(['year', 'episode', 'winner']).iterrows():
        result = r['method'] + (f' · {int(r.ko_seconds)}s' if pd.notna(r.ko_seconds) else '')
        urls = r.source_urls.split(' | ')
        labels = (['Fight results', 'Winner profile', 'Loser profile'] if r.year != 2023
                  else [f'Official profile {i+1}' for i in range(len(urls))])
        sources = [html.A(labels[i], href=url, target='_blank', rel='noopener noreferrer') for i, url in enumerate(urls)]
        rows.append(
            html.Tr(
                [
                    html.Td(str(r.year)),
                    html.Td(str(r.episode)),
                    html.Td(r.winner),
                    html.Td(r.winner_type),
                    html.Td(r.loser),
                    html.Td(r.loser_type),
                    html.Td(result),
                    html.Td(sources),
                ]
            )
        )
    knockout_count = int((selected.method == 'KO').sum())
    robot_count = len(set(selected.winner) | set(selected.loser))
    unknown_count = int(((selected.winner_family == 'Unknown') | (selected.loser_family == 'Unknown')).sum())
    metrics = [
        html.Div([html.Strong(str(value)), html.Span(label)])
        for value, label in [
            (len(selected), 'recorded fights'),
            (robot_count, 'distinct robots'),
            (knockout_count, 'knockout finishes'),
            (unknown_count, 'fights with unknown weapons'),
        ]
    ]
    status = (
        f'Showing {len(selected)} of {len(df)} recorded fights'
        + (f' · Season: {year}' if year != 'all' else '')
        + (f' · Weapon family: {family}' if family else '')
        + (f' · Robot: {robot}' if robot else '')
    )
    return fig, bars, matrix, variant_fig, dots, html.Table(rows), status, metrics


if __name__ == '__main__':
    app.run(debug=False, port=8051)

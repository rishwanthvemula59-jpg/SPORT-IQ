"""Member 2 — Player Performance Analytics (Modules III & VIII)."""
import dash_mantine_components as dmc
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html
from dash_iconify import DashIconify

from components.explanation_drawer import explanation_card
from components.statistics_card import stat_card
from database.repositories import get_player_match_stats_df, get_player_season_stats_df
from theme.colors import DEEP_NAVY, ORANGE_CAP, PRIMARY_BLUE, SECONDARY_TEXT, SUCCESS_GREEN, WARNING_AMBER
from theme.component_styles import CARD_STYLE
from visualization.chart_theme import apply_sportiq_theme


def _get_player_lists():
    pms = get_player_match_stats_df()
    if pms.empty:
        return [], []
    bat_inns = pms[pms["balls_faced"] > 0].groupby("player_name")["match_id"].nunique()
    bowl_inns = pms[pms["balls_bowled"] >= 6].groupby("player_name")["match_id"].nunique()
    batters = sorted(bat_inns[bat_inns >= 2].index.tolist())
    bowlers = sorted(bowl_inns[bowl_inns >= 2].index.tolist())
    return batters, bowlers


def layout(selected_season: str = "ALL"):
    batters, bowlers = _get_player_lists()
    b1_def = "V Kohli" if "V Kohli" in batters else (batters[0] if batters else None)
    b2_def = "RG Sharma" if "RG Sharma" in batters else (batters[1] if len(batters) > 1 else b1_def)
    bw1_def = "JJ Bumrah" if "JJ Bumrah" in bowlers else (bowlers[0] if bowlers else None)
    bw2_def = bowlers[1] if len(bowlers) > 1 else bw1_def

    return html.Div(
        children=[
            dmc.Group(
                justify="space-between",
                mb="md",
                wrap="wrap",
                children=[
                    html.Div(
                        children=[
                            dmc.Badge("MEMBER 2 | MODULES III & VIII", color="indigo", variant="light", mb=4),
                            dmc.Title("Player Performance Analytics — Who Is Performing Well?", order=2, c=DEEP_NAVY),
                            dmc.Text(
                                "Compare batters separately from bowlers — consistency (σ) is always shown with number of innings played.",
                                size="sm",
                                c=SECONDARY_TEXT,
                            ),
                        ]
                    ),
                    dmc.Anchor(
                        href="/player-dna",
                        underline="never",
                        children=dmc.Button("Next: Player DNA →", color="orange", radius="xl"),
                    ),
                ],
            ),
            explanation_card(
                title="Mean (μ), Std Dev (σ) & Relative Consistency (CV%)",
                simple_text="A batter averaging 42 with swings of ±28 is steadier than one averaging 31 with swings of ±28! We use CV% (σ ÷ mean) so high-scoring players aren't unfairly penalized—lower CV% means MORE consistent.",
                technical_text="Raw standard deviation (σ) depends on the scale of a player's mean (μ). Coefficient of Variation (CV = σ / μ × 100%) normalizes spread relative to mean, giving a fair apples-to-apples consistency comparison for both batters (runs/innings) and bowlers (economy/match).",
                formula="σ = sqrt( Σ(x_i - μ)² / N )   |   CV% = (σ / μ) × 100%   (Lower CV% = More Consistent)",
                cricket_example="V Kohli (μ=42.19, σ=28.85) has CV=68.4% over 16 inns vs RG Sharma (μ=31.44, σ=28.26) with CV=89.9% over 9 inns — so V Kohli is more consistent!",
            ),
            dmc.Tabs(
                value="batters",
                variant="pills",
                mb="lg",
                children=[
                    dmc.TabsList(
                        mb="md",
                        children=[
                            dmc.TabsTab("Batters Comparison", value="batters", leftSection=DashIconify(icon="mdi:cricket", width=16)),
                            dmc.TabsTab("Bowlers Comparison", value="bowlers", leftSection=DashIconify(icon="mdi:baseball", width=16)),
                        ],
                    ),
                    # TAB 1: BATTERS
                    dmc.TabsPanel(
                        value="batters",
                        children=[
                            dmc.Paper(
                                style=CARD_STYLE,
                                mb="lg",
                                children=dmc.Grid(
                                    children=[
                                        dmc.GridCol(
                                            span={"base": 12, "md": 6},
                                            children=dmc.Select(
                                                id="pa-bat-1",
                                                label="Batter 1",
                                                data=[{"value": p, "label": p} for p in batters],
                                                value=b1_def,
                                                searchable=True,
                                            ),
                                        ),
                                        dmc.GridCol(
                                            span={"base": 12, "md": 6},
                                            children=dmc.Select(
                                                id="pa-bat-2",
                                                label="Batter 2",
                                                data=[{"value": p, "label": p} for p in batters],
                                                value=b2_def,
                                                searchable=True,
                                            ),
                                        ),
                                    ]
                                ),
                            ),
                            html.Div(id="pa-bat-kpis"),
                            dmc.Grid(
                                mb="lg",
                                children=[
                                    dmc.GridCol(span={"base": 12, "md": 6}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(id="pa-bat-box", config={"displayModeBar": False}))),
                                    dmc.GridCol(span={"base": 12, "md": 6}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(id="pa-bat-trend", config={"displayModeBar": False}))),
                                ],
                            ),
                        ],
                    ),
                    # TAB 2: BOWLERS
                    dmc.TabsPanel(
                        value="bowlers",
                        children=[
                            dmc.Paper(
                                style=CARD_STYLE,
                                mb="lg",
                                children=dmc.Grid(
                                    children=[
                                        dmc.GridCol(
                                            span={"base": 12, "md": 6},
                                            children=dmc.Select(
                                                id="pa-bowl-1",
                                                label="Bowler 1",
                                                data=[{"value": p, "label": p} for p in bowlers],
                                                value=bw1_def,
                                                searchable=True,
                                            ),
                                        ),
                                        dmc.GridCol(
                                            span={"base": 12, "md": 6},
                                            children=dmc.Select(
                                                id="pa-bowl-2",
                                                label="Bowler 2",
                                                data=[{"value": p, "label": p} for p in bowlers],
                                                value=bw2_def,
                                                searchable=True,
                                            ),
                                        ),
                                    ]
                                ),
                            ),
                            html.Div(id="pa-bowl-kpis"),
                            dmc.Grid(
                                mb="lg",
                                children=[
                                    dmc.GridCol(span={"base": 12, "md": 6}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(id="pa-bowl-box", config={"displayModeBar": False}))),
                                    dmc.GridCol(span={"base": 12, "md": 6}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(id="pa-bowl-trend", config={"displayModeBar": False}))),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
            dmc.Paper(
                style=CARD_STYLE,
                children=dmc.Group(
                    justify="space-between",
                    children=[
                        dmc.Text("Handover: Now we understand batting and bowling consistency. Let's discover player archetypes next!", fw=600, c=PRIMARY_BLUE),
                        dmc.Anchor(href="/player-dna", underline="never", children=dmc.Button("Go to Member 3 →", color="orange", radius="xl", size="xs")),
                    ],
                ),
            ),
        ]
    )


def _h2h_verdict_card(title: str, p1: str, p2: str, n1: int, n2: int, rows_spec: list, score1: float, score2: float):
    """
    Build a holistic head-to-head comparison card showing each cricket metric
    (Runs/Wickets, Avg, Strike Rate/Economy, Consistency CV%/σ) and overall winner.
    Each tuple in rows_spec: (label, v1_disp, v2_disp, v1_num, v2_num, higher_is_better)
    """
    min_n = min(n1, n2)
    wins1, wins2 = 0, 0
    table_rows = []
    for label, v1_disp, v2_disp, v1_num, v2_num, higher_better in rows_spec:
        if v1_num is None or v2_num is None or v1_num == v2_num:
            winner_badge = dmc.Badge("Tie", color="gray", variant="light", size="xs")
        elif (v1_num > v2_num) if higher_better else (v1_num < v2_num):
            wins1 += 1
            winner_badge = dmc.Badge(p1, color="indigo", variant="light", size="xs")
        else:
            wins2 += 1
            winner_badge = dmc.Badge(p2, color="orange", variant="light", size="xs")
        table_rows.append(
            dmc.TableTr(
                [
                    dmc.TableTd(dmc.Text(label, size="xs", fw=600)),
                    dmc.TableTd(dmc.Text(v1_disp, size="xs")),
                    dmc.TableTd(dmc.Text(v2_disp, size="xs")),
                    dmc.TableTd(winner_badge),
                ]
            )
        )

    if score1 > score2:
        overall = f"{p1} leads overall ({score1} vs {score2} Impact Score • wins {wins1}–{wins2} categories across {n1} vs {n2} inns)."
        overall_color = "indigo"
    elif score2 > score1:
        overall = f"{p2} leads overall ({score2} vs {score1} Impact Score • wins {wins2}–{wins1} categories across {n2} vs {n1} inns)."
        overall_color = "orange"
    else:
        overall = f"{p1} and {p2} are tied overall ({score1} vs {score2} Impact Score)."
        overall_color = "gray"

    warning = (
        dmc.Alert(
            color="yellow",
            variant="light",
            mt="xs",
            children=f"Sample-size note: One player has only {min_n} innings — interpret small samples carefully.",
        )
        if min_n < 5
        else None
    )

    no_caps = {"textTransform": "none"}
    return dmc.Paper(
        style={**CARD_STYLE, "borderLeft": f"4px solid {PRIMARY_BLUE if score1 >= score2 else ORANGE_CAP}", "padding": "16px 20px"},
        mb="lg",
        children=[
            dmc.Group(
                justify="space-between",
                wrap="wrap",
                gap="sm",
                mb="sm",
                children=[
                    html.Div(
                        children=[
                            dmc.Text(title, fw=700, size="sm", c=DEEP_NAVY),
                            dmc.Text(overall, size="sm", c=SECONDARY_TEXT),
                        ]
                    ),
                    dmc.Group(
                        gap="xs",
                        children=[
                            dmc.Badge(f"{p1}: {score1}/100", color="indigo", variant="filled", size="md", style=no_caps),
                            dmc.Badge(f"{p2}: {score2}/100", color="orange", variant="filled", size="md", style=no_caps),
                            dmc.Badge(f"Categories {wins1}–{wins2}", color=overall_color, variant="light", size="md", style=no_caps),
                        ],
                    ),
                ],
            ),
            html.Div(
                style={"overflowX": "auto"},
                children=dmc.Table(
                    striped=True,
                    highlightOnHover=True,
                    withTableBorder=True,
                    fz="xs",
                    children=[
                        dmc.TableThead(
                            dmc.TableTr(
                                [
                                    dmc.TableTh("Metric"),
                                    dmc.TableTh(f"{p1} ({n1} inns)"),
                                    dmc.TableTh(f"{p2} ({n2} inns)"),
                                    dmc.TableTh("Better"),
                                ]
                            )
                        ),
                        dmc.TableTbody(table_rows),
                    ],
                ),
            ),
            warning,
        ],
    )


@callback(
    Output("pa-bat-kpis", "children"),
    Output("pa-bat-box", "figure"),
    Output("pa-bat-trend", "figure"),
    Input("pa-bat-1", "value"),
    Input("pa-bat-2", "value"),
)
def update_batter_comparison(p1: str, p2: str):
    pms = get_player_match_stats_df()
    if pms.empty or not p1 or not p2:
        return html.Div(), go.Figure(), go.Figure()

    sub = pms[(pms["player_name"].isin([p1, p2])) & (pms["balls_faced"] > 0)].copy()

    def _bat_stats(name: str):
        df = sub[sub["player_name"] == name]
        inns = int(len(df))
        runs = int(df["runs_scored"].sum())
        dism = int(df["dismissed"].sum())
        avg = round(runs / dism, 2) if dism > 0 else runs
        mu = round(float(df["runs_scored"].mean()), 2) if inns > 0 else 0.0
        std = round(float(df["runs_scored"].std(ddof=0) or 0), 2)
        cv = round((std / mu) * 100.0, 1) if mu > 0 else None
        sr = round(runs * 100.0 / max(int(df["balls_faced"].sum()), 1), 2)
        return runs, avg, mu, std, cv, sr, inns

    r1, a1, m1, s1, cv1, sr1, n1 = _bat_stats(p1)
    r2, a2, m2, s2, cv2, sr2, n2 = _bat_stats(p2)

    def _bat_impact(runs, avg, sr, cv):
        r_pts = min(1.0, runs / 700.0) * 30.0
        a_pts = min(1.0, avg / 55.0) * 25.0
        sr_pts = min(1.0, sr / 170.0) * 25.0
        c_pts = max(0.0, min(1.0, (130.0 - (cv if cv is not None else 130.0)) / 80.0)) * 20.0
        return round(r_pts + a_pts + sr_pts + c_pts, 1)

    sc1 = _bat_impact(r1, a1, sr1, cv1)
    sc2 = _bat_impact(r2, a2, sr2, cv2)

    bat_rows = [
        ("Total Runs", f"{r1:,}", f"{r2:,}", r1, r2, True),
        ("Batting Average", f"{a1}", f"{a2}", a1, a2, True),
        ("Strike Rate", f"{sr1}", f"{sr2}", sr1, sr2, True),
        ("Consistency (CV% | σ)", f"{cv1 if cv1 is not None else 'N/A'}% (σ={s1})", f"{cv2 if cv2 is not None else 'N/A'}% (σ={s2})", cv1, cv2, False),
        ("Innings Played", f"{n1}", f"{n2}", n1, n2, True),
    ]

    kpis = html.Div(
        children=[
            dmc.SimpleGrid(
                cols={"base": 2, "md": 4},
                spacing="md",
                mb="md",
                children=[
                    stat_card(f"{p1} Runs ({n1} inns)", f"{r1:,}", f"Avg: {a1} | SR: {sr1}", "mdi:account", PRIMARY_BLUE),
                    stat_card(f"{p1} Impact Score", f"{sc1} / 100", f"CV: {cv1 if cv1 is not None else 'N/A'}% | σ = {s1}", "mdi:trophy", SUCCESS_GREEN),
                    stat_card(f"{p2} Runs ({n2} inns)", f"{r2:,}", f"Avg: {a2} | SR: {sr2}", "mdi:account", ORANGE_CAP),
                    stat_card(f"{p2} Impact Score", f"{sc2} / 100", f"CV: {cv2 if cv2 is not None else 'N/A'}% | σ = {s2}", "mdi:trophy", SUCCESS_GREEN),
                ],
            ),
            _h2h_verdict_card(
                "Overall Batter Impact Comparison (30% Runs + 25% Avg + 25% SR + 20% Consistency)",
                p1, p2, n1, n2, bat_rows, sc1, sc2,
            ),
        ]
    )

    color_map = {p1: PRIMARY_BLUE, p2: ORANGE_CAP}
    box_df = sub.copy()
    box_df["Player (CV%, σ, inns)"] = box_df["player_name"].map({
        p1: f"{p1} (CV={cv1}%, σ={s1}, {n1} inns)",
        p2: f"{p2} (CV={cv2}%, σ={s2}, {n2} inns)",
    })
    fig_box = px.box(
        box_df,
        x="Player (CV%, σ, inns)",
        y="runs_scored",
        color="player_name",
        color_discrete_map=color_map,
        points="outliers",
    )
    apply_sportiq_theme(fig_box, "Batting Score Spread & Consistency", height=360)
    fig_box.update_layout(showlegend=False, xaxis_title="", yaxis_title="Runs Scored")

    trend_df = sub.sort_values(["player_name", "match_date", "match_id"]).copy()
    trend_df["Innings #"] = trend_df.groupby("player_name").cumcount() + 1
    fig_line = px.line(
        trend_df,
        x="Innings #",
        y="runs_scored",
        color="player_name",
        color_discrete_map=color_map,
        markers=True,
        labels={"runs_scored": "Runs Scored", "player_name": ""},
    )
    apply_sportiq_theme(fig_line, "Innings-by-Innings Runs Trend", height=360)
    fig_line.update_layout(legend={"orientation": "h", "yanchor": "top", "y": -0.2, "xanchor": "center", "x": 0.5}, margin={"b": 68})
    return kpis, fig_box, fig_line


@callback(
    Output("pa-bowl-kpis", "children"),
    Output("pa-bowl-box", "figure"),
    Output("pa-bowl-trend", "figure"),
    Input("pa-bowl-1", "value"),
    Input("pa-bowl-2", "value"),
)
def update_bowler_comparison(p1: str, p2: str):
    pms = get_player_match_stats_df()
    if pms.empty or not p1 or not p2:
        return html.Div(), go.Figure(), go.Figure()

    sub = pms[(pms["player_name"].isin([p1, p2])) & (pms["balls_bowled"] >= 6)].copy()
    sub["match_econ"] = (sub["runs_conceded"] * 6.0 / sub["balls_bowled"]).round(2)

    def _bowl_stats(name: str):
        df = sub[sub["player_name"] == name]
        inns = int(len(df))
        wkts = int(df["wickets_taken"].sum())
        rc = int(df["runs_conceded"].sum())
        bb = int(df["balls_bowled"].sum())
        econ = round(rc * 6.0 / bb, 2) if bb > 0 else 0.0
        b_avg = round(rc / wkts, 2) if wkts > 0 else None
        mu_econ = round(float(df["match_econ"].mean()), 2) if inns > 0 else 0.0
        std_econ = round(float(df["match_econ"].std(ddof=0) or 0), 2)
        cv_econ = round((std_econ / mu_econ) * 100.0, 1) if mu_econ > 0 else None
        return wkts, econ, b_avg, mu_econ, std_econ, cv_econ, inns

    w1, e1, ba1, m1, s1, cv1, n1 = _bowl_stats(p1)
    w2, e2, ba2, m2, s2, cv2, n2 = _bowl_stats(p2)

    def _bowl_impact(wkts, econ, b_avg, cv):
        w_pts = min(1.0, wkts / 25.0) * 35.0
        e_pts = max(0.0, min(1.0, (12.0 - econ) / 5.5)) * 30.0
        a_pts = max(0.0, min(1.0, (45.0 - (b_avg if b_avg is not None else 45.0)) / 30.0)) * 20.0
        c_pts = max(0.0, min(1.0, (80.0 - (cv if cv is not None else 80.0)) / 60.0)) * 15.0
        return round(w_pts + e_pts + a_pts + c_pts, 1)

    sc1 = _bowl_impact(w1, e1, ba1, cv1)
    sc2 = _bowl_impact(w2, e2, ba2, cv2)

    bowl_rows = [
        ("Total Wickets", f"{w1}", f"{w2}", w1, w2, True),
        ("Economy Rate", f"{e1}", f"{e2}", e1, e2, False),
        ("Bowling Average", f"{ba1 if ba1 is not None else 'N/A'}", f"{ba2 if ba2 is not None else 'N/A'}", ba1, ba2, False),
        ("Econ Consistency (CV% | σ)", f"{cv1 if cv1 is not None else 'N/A'}% (σ={s1})", f"{cv2 if cv2 is not None else 'N/A'}% (σ={s2})", cv1, cv2, False),
        ("Innings Bowled", f"{n1}", f"{n2}", n1, n2, True),
    ]

    kpis = html.Div(
        children=[
            dmc.SimpleGrid(
                cols={"base": 2, "md": 4},
                spacing="md",
                mb="md",
                children=[
                    stat_card(f"{p1} Wickets ({n1} inns)", f"{w1}", f"Econ: {e1} | Avg: {ba1 if ba1 is not None else 'N/A'}", "mdi:baseball", PRIMARY_BLUE),
                    stat_card(f"{p1} Impact Score", f"{sc1} / 100", f"CV: {cv1 if cv1 is not None else 'N/A'}% | σ = {s1}", "mdi:trophy", SUCCESS_GREEN),
                    stat_card(f"{p2} Wickets ({n2} inns)", f"{w2}", f"Econ: {e2} | Avg: {ba2 if ba2 is not None else 'N/A'}", "mdi:baseball", ORANGE_CAP),
                    stat_card(f"{p2} Impact Score", f"{sc2} / 100", f"CV: {cv2 if cv2 is not None else 'N/A'}% | σ = {s2}", "mdi:trophy", SUCCESS_GREEN),
                ],
            ),
            _h2h_verdict_card(
                "Overall Bowler Impact Comparison (35% Wickets + 30% Economy + 20% Avg + 15% Consistency)",
                p1, p2, n1, n2, bowl_rows, sc1, sc2,
            ),
        ]
    )

    color_map = {p1: PRIMARY_BLUE, p2: ORANGE_CAP}
    box_df = sub.copy()
    box_df["Player (CV%, σ, inns)"] = box_df["player_name"].map({
        p1: f"{p1} (CV={cv1}%, σ={s1}, {n1} inns)",
        p2: f"{p2} (CV={cv2}%, σ={s2}, {n2} inns)",
    })
    fig_box = px.box(
        box_df,
        x="Player (CV%, σ, inns)",
        y="match_econ",
        color="player_name",
        color_discrete_map=color_map,
        points="outliers",
    )
    apply_sportiq_theme(fig_box, "Match Economy Spread & Consistency", height=360)
    fig_box.update_layout(showlegend=False, xaxis_title="", yaxis_title="Economy Rate (Runs / Over)")

    trend_df = sub.sort_values(["player_name", "match_date", "match_id"]).copy()
    trend_df["Innings #"] = trend_df.groupby("player_name").cumcount() + 1
    fig_line = px.line(
        trend_df,
        x="Innings #",
        y="match_econ",
        color="player_name",
        color_discrete_map=color_map,
        markers=True,
        labels={"match_econ": "Economy Rate", "player_name": ""},
    )
    apply_sportiq_theme(fig_line, "Innings-by-Innings Economy Trend", height=360)
    fig_line.update_layout(legend={"orientation": "h", "yanchor": "top", "y": -0.2, "xanchor": "center", "x": 0.5}, margin={"b": 68})
    return kpis, fig_box, fig_line

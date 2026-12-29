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


def _consistency_banner(
    title: str,
    p1: str,
    mu1: float,
    s1: float,
    cv1: float,
    n1: int,
    p2: str,
    mu2: float,
    s2: float,
    cv2: float,
    n2: int,
    unit: str,
):
    min_n = min(n1, n2)
    if cv1 is None or cv2 is None:
        verdict = f"Cannot compute relative CV% because one player has mean 0 {unit}."
        diff_badge = "ΔCV = N/A"
    else:
        cv_diff = round(abs(cv1 - cv2), 1)
        if cv1 < cv2:
            verdict = (
                f"{p1} (CV = {cv1}%, σ = {s1}, μ = {mu1} over {n1} inns) is more consistent than "
                f"{p2} (CV = {cv2}%, σ = {s2}, μ = {mu2} over {n2} inns) — lower relative spread by ΔCV = {cv_diff}%."
            )
        elif cv2 < cv1:
            verdict = (
                f"{p2} (CV = {cv2}%, σ = {s2}, μ = {mu2} over {n2} inns) is more consistent than "
                f"{p1} (CV = {cv1}%, σ = {s1}, μ = {mu1} over {n1} inns) — lower relative spread by ΔCV = {cv_diff}%."
            )
        else:
            verdict = f"{p1} ({n1} inns) and {p2} ({n2} inns) have identical relative consistency (CV = {cv1}%)."
        diff_badge = f"ΔCV = {cv_diff}%"

    warning = (
        dmc.Alert(
            color="yellow",
            variant="light",
            mt="xs",
            children=f"Sample-size note: One player has only {min_n} innings — compare consistency carefully against a larger sample.",
        )
        if min_n < 5
        else None
    )

    no_caps = {"textTransform": "none"}
    return dmc.Paper(
        style={**CARD_STYLE, "borderLeft": f"4px solid {SUCCESS_GREEN if min_n >= 5 else WARNING_AMBER}", "padding": "14px 20px"},
        mb="lg",
        children=[
            dmc.Group(
                justify="space-between",
                wrap="wrap",
                gap="sm",
                children=[
                    html.Div(
                        children=[
                            dmc.Text(title, fw=700, size="sm", c=DEEP_NAVY),
                            dmc.Text(verdict, size="sm", c=SECONDARY_TEXT),
                        ]
                    ),
                    dmc.Group(
                        gap="xs",
                        children=[
                            dmc.Badge(f"{p1}: CV={cv1 if cv1 is not None else 'N/A'}% | σ={s1} ({n1} inns)", color="indigo", variant="light", size="md", style=no_caps),
                            dmc.Badge(f"{p2}: CV={cv2 if cv2 is not None else 'N/A'}% | σ={s2} ({n2} inns)", color="orange", variant="light", size="md", style=no_caps),
                            dmc.Badge(diff_badge, color="green", variant="filled", size="md", style=no_caps),
                        ],
                    ),
                ],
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

    kpis = html.Div(
        children=[
            dmc.SimpleGrid(
                cols={"base": 2, "md": 4},
                spacing="md",
                mb="md",
                children=[
                    stat_card(f"{p1} Runs ({n1} inns)", f"{r1:,}", f"Avg: {a1} | Mean: {m1} | SR: {sr1}", "mdi:account", PRIMARY_BLUE),
                    stat_card(f"{p1} Consistency (CV%)", f"CV = {cv1 if cv1 is not None else 'N/A'}%", f"σ = {s1} across {n1} inns (lower CV = steadier)", "mdi:chart-bell-curve", SUCCESS_GREEN),
                    stat_card(f"{p2} Runs ({n2} inns)", f"{r2:,}", f"Avg: {a2} | Mean: {m2} | SR: {sr2}", "mdi:account", ORANGE_CAP),
                    stat_card(f"{p2} Consistency (CV%)", f"CV = {cv2 if cv2 is not None else 'N/A'}%", f"σ = {s2} across {n2} inns (lower CV = steadier)", "mdi:chart-bell-curve", SUCCESS_GREEN),
                ],
            ),
            _consistency_banner(
                "Batter Consistency Comparison (CV% = σ ÷ μ × 100%)",
                p1, m1, s1, cv1, n1,
                p2, m2, s2, cv2, n2,
                "runs",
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

    kpis = html.Div(
        children=[
            dmc.SimpleGrid(
                cols={"base": 2, "md": 4},
                spacing="md",
                mb="md",
                children=[
                    stat_card(f"{p1} Wickets ({n1} inns)", f"{w1}", f"Econ: {e1} | Avg: {ba1 if ba1 is not None else 'N/A'}", "mdi:baseball", PRIMARY_BLUE),
                    stat_card(f"{p1} Econ Consistency (CV%)", f"CV = {cv1 if cv1 is not None else 'N/A'}%", f"σ = {s1} across {n1} inns (lower CV = steadier)", "mdi:chart-bell-curve", SUCCESS_GREEN),
                    stat_card(f"{p2} Wickets ({n2} inns)", f"{w2}", f"Econ: {e2} | Avg: {ba2 if ba2 is not None else 'N/A'}", "mdi:baseball", ORANGE_CAP),
                    stat_card(f"{p2} Econ Consistency (CV%)", f"CV = {cv2 if cv2 is not None else 'N/A'}%", f"σ = {s2} across {n2} inns (lower CV = steadier)", "mdi:chart-bell-curve", SUCCESS_GREEN),
                ],
            ),
            _consistency_banner(
                "Bowler Economy Consistency (CV% = σ ÷ μ × 100%)",
                p1, m1, s1, cv1, n1,
                p2, m2, s2, cv2, n2,
                "runs/ov",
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

"""Member 5 — Smart Playing XI Builder (Module VII: Recommendations & Field Formation)."""
import dash_mantine_components as dmc
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, State, callback, dcc, html

from components.explanation_drawer import explanation_card
from components.statistics_card import stat_card
from database.repositories import (
    get_player_features_df,
    get_player_match_stats_df,
    get_player_season_stats_df,
    get_teams,
    get_venues,
)
from recommendations.optimizer import optimize_playing_xi
from theme.colors import DEEP_NAVY, ORANGE_CAP, PRIMARY_BLUE, SECONDARY_TEXT, SUCCESS_GREEN, WHITE
from theme.component_styles import CARD_STYLE
from visualization.chart_theme import apply_sportiq_theme


def _build_field_formation(selected_df: pd.DataFrame) -> go.Figure:
    """Plot all 11 selected players on a realistic top-down cricket ground."""
    coords = [
        (0.0, 0.72), (-0.32, 0.55), (0.32, 0.55),
        (-0.55, 0.25), (0.0, 0.22), (0.55, 0.25),
        (-0.48, -0.18), (0.48, -0.18),
        (-0.28, -0.58), (0.0, -0.68), (0.28, -0.58),
    ]
    fig = go.Figure()
    # Outer outfield
    fig.add_shape(type="circle", x0=-1, y0=-1, x1=1, y1=1, fillcolor="#1E7F43", line={"color": WHITE, "width": 3}, layer="below")
    # 30-yard circle
    fig.add_shape(type="circle", x0=-0.48, y0=-0.48, x1=0.48, y1=0.48, line={"color": "rgba(255,255,255,0.65)", "width": 2, "dash": "dash"}, layer="below")
    # Pitch rectangle
    fig.add_shape(type="rect", x0=-0.06, y0=-0.18, x1=0.06, y1=0.18, fillcolor="#E6D5B8", line={"color": WHITE, "width": 1.5}, layer="below")

    xs, ys, labels, hovers, colors = [], [], [], [], []
    role_color = {"Batter": ORANGE_CAP, "All-Rounder": "#3B82F6", "Bowler": DEEP_NAVY}
    for i, (_, row) in enumerate(selected_df.iterrows()):
        x, y = coords[i % len(coords)]
        xs.append(x)
        ys.append(y)
        short = row["player_name"].split()[-1]
        labels.append(f"{i + 1}. {short}")
        nat = "Overseas" if int(row.get("is_overseas", 0) or 0) == 1 else "Indian"
        hovers.append(
            f"<b>{row['player_name']}</b> ({row.get('role', 'Player')} • {nat})<br>"
            f"Total Score: {row['suitability_score']} (Base {row['base_score']} | Opp {row['opp_bonus']:+.1f} | Venue {row['venue_bonus']:+.1f})<br>"
            f"Runs: {int(row['runs']):,} | Avg: {row['batting_avg'] or 'N/A'} | Wkts: {int(row['wickets'])}"
        )
        colors.append(role_color.get(row.get("role", "Batter"), PRIMARY_BLUE))

    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode="markers+text",
            text=labels,
            textposition="bottom center",
            textfont={"color": WHITE, "size": 11, "family": "Arial"},
            hovertext=hovers,
            hoverinfo="text",
            marker={"size": 22, "color": colors, "line": {"color": WHITE, "width": 2}},
        )
    )
    fig.update_layout(
        title={"text": "Optimal Playing XI — Field Formation", "font": {"size": 15, "color": DEEP_NAVY}},
        height=420,
        margin={"l": 16, "r": 16, "t": 44, "b": 16},
        paper_bgcolor=WHITE,
        plot_bgcolor=WHITE,
        xaxis={"visible": False, "range": [-1.15, 1.15], "scaleanchor": "y"},
        yaxis={"visible": False, "range": [-1.12, 1.12]},
        showlegend=False,
    )
    return fig


def layout(selected_season: str = "ALL"):
    teams = get_teams()
    venues = get_venues()
    pf = get_player_features_df()
    players = sorted(pf["player_name"].dropna().unique().tolist()) if not pf.empty else []

    return html.Div(
        children=[
            dmc.Group(
                justify="space-between",
                mb="md",
                wrap="wrap",
                children=[
                    html.Div(
                        children=[
                            dmc.Badge("MEMBER 5 | MODULE VII", color="indigo", variant="light", mb=4),
                            dmc.Title("Smart Playing XI Builder — Who Should Play Tomorrow?", order=2, c=DEEP_NAVY),
                            dmc.Text(
                                "Pick a franchise, exclude injured players, lock must-play stars, and let the optimizer build your best 11.",
                                size="sm",
                                c=SECONDARY_TEXT,
                            ),
                        ]
                    ),
                    dmc.Anchor(
                        href="/match-center",
                        underline="never",
                        children=dmc.Button("Next: Match Center →", color="orange", radius="xl"),
                    ),
                ],
            ),
            explanation_card(
                title="Role-Aware Suitability Scoring & Constraint Optimization",
                simple_text="Batters are judged by batting, bowlers are judged by bowling, and all-rounders are judged by both! Then the optimizer picks the strongest 11-player team while guaranteeing enough bowlers.",
                technical_text="Each role uses its own normalized 0–100 scale: Batters (40% Avg + 40% SR + 20% Recent Form), Bowlers (45% Wickets + 35% Economy + 20% Bowling SR), All-Rounders (50% Batting Score + 50% Bowling Score). The optimizer maximizes total team score subject to 11 unique players, min bowling depth, locks, and exclusions.",
                formula="Batter = 0.4·Avg + 0.4·SR + 0.2·Form  |  Bowler = 0.45·Wkts + 0.35·Econ + 0.2·BSR  |  AR = 0.5·Bat + 0.5·Bowl",
                cricket_example="A pure bowler with 18 wickets and 7.1 economy now scores high without being penalized for not batting!",
            ),
            dmc.Paper(
                style=CARD_STYLE,
                mb="lg",
                children=dmc.Grid(
                    align="end",
                    children=[
                        dmc.GridCol(
                            span={"base": 12, "md": 4},
                            children=dmc.Select(
                                id="tb-team-select",
                                label="Your Team Pool",
                                data=[{"value": "ALL", "label": "All-Star Pool (All Teams)"}] + [{"value": t, "label": t} for t in teams],
                                value="ALL",
                            ),
                        ),
                        dmc.GridCol(
                            span={"base": 12, "md": 4},
                            children=dmc.Select(
                                id="tb-opponent-select",
                                label="Opponent Team",
                                data=[{"value": "ANY", "label": "Any Opponent"}] + [{"value": t, "label": t} for t in teams],
                                value="ANY",
                            ),
                        ),
                        dmc.GridCol(
                            span={"base": 12, "md": 4},
                            children=dmc.Select(
                                id="tb-venue-select",
                                label="Ground / Stadium",
                                data=[{"value": "ANY", "label": "Any Ground"}] + [{"value": v, "label": v} for v in venues],
                                value="ANY",
                                searchable=True,
                            ),
                        ),
                        dmc.GridCol(
                            span={"base": 12, "md": 4},
                            children=dmc.MultiSelect(
                                id="tb-lock-select",
                                label="Lock Must-Play Players",
                                data=[{"value": p, "label": p} for p in players],
                                placeholder="Keep in XI...",
                                searchable=True,
                            ),
                        ),
                        dmc.GridCol(
                            span={"base": 12, "md": 4},
                            children=dmc.MultiSelect(
                                id="tb-exclude-select",
                                label="Exclude Injured Players",
                                data=[{"value": p, "label": p} for p in players],
                                placeholder="Replace automatically...",
                                searchable=True,
                            ),
                        ),
                        dmc.GridCol(
                            span={"base": 12, "md": 4},
                            children=dmc.Button(
                                "GENERATE BEST XI",
                                id="tb-generate-btn",
                                color="orange",
                                radius="xl",
                                fullWidth=True,
                            ),
                        ),
                    ],
                ),
            ),
            html.Div(
                id="tb-xi-output",
                children=dmc.Paper(
                    style={**CARD_STYLE, "textAlign": "center", "padding": "36px 24px"},
                    children=[
                        dmc.Title("Ready to Build Your Smart Playing XI?", order=4, c=DEEP_NAVY, mb="xs"),
                        dmc.Text(
                            "Select Your Team Pool, Opponent Team, Ground / Stadium, and any locked or excluded players above — then click GENERATE BEST XI.",
                            size="sm",
                            c=SECONDARY_TEXT,
                        ),
                    ],
                ),
            ),
            dmc.Paper(
                style=CARD_STYLE,
                mt="lg",
                children=dmc.Group(
                    justify="space-between",
                    children=[
                        dmc.Text("Handover: Our smartest Playing XI is ready! Let's simulate a live match next.", fw=600, c=PRIMARY_BLUE),
                        dmc.Anchor(href="/match-center", underline="never", children=dmc.Button("Go to Member 6 →", color="orange", radius="xl", size="xs")),
                    ],
                ),
            ),
        ]
    )


@callback(
    Output("tb-xi-output", "children"),
    Input("tb-generate-btn", "n_clicks"),
    State("tb-team-select", "value"),
    State("tb-opponent-select", "value"),
    State("tb-venue-select", "value"),
    State("tb-lock-select", "value"),
    State("tb-exclude-select", "value"),
    prevent_initial_call=True,
)
def generate_playing_xi(n_clicks, team_name: str, opponent_name: str, venue_name: str, locked_names: list, excluded_names: list):
    if not n_clicks:
        return dmc.Paper(
            style={**CARD_STYLE, "textAlign": "center", "padding": "36px 24px"},
            children=dmc.Text(
                "Select your options above and click GENERATE BEST XI.",
                size="sm",
                c=SECONDARY_TEXT,
            ),
        )
    pf = get_player_features_df()
    pss = get_player_season_stats_df()
    pms = get_player_match_stats_df()
    if pf.empty:
        return dmc.Text("No player features available.", size="sm")

    pool = pf[pf["matches"] >= 3].copy()
    if team_name and team_name != "ALL" and not pss.empty:
        team_pids = set(pss[pss["team_name"] == team_name]["player_id"].unique())
        pool = pool[pool["player_id"].isin(team_pids)].copy()

    # Do not select players who play for the opponent in this matchup if choosing All-Star pool
    if opponent_name and opponent_name != "ANY" and (not team_name or team_name == "ALL") and not pss.empty:
        opp_pids = set(pss[pss["team_name"] == opponent_name]["player_id"].unique())
        filtered_pool = pool[~pool["player_id"].isin(opp_pids)]
        if len(filtered_pool) >= 11:
            pool = filtered_pool.copy()

    if pool.empty:
        return dmc.Alert("No eligible players found for this selection.", color="orange")

    # Role-aware 0-100 suitability scoring (never penalize bowlers for batting!)
    max_wkts = max(float(pool["wickets"].max()), 1.0)
    bat_norm = (
        (pool["batting_avg"].fillna(0) / 45.0).clip(0, 1.0) * 0.40
        + (pool["strike_rate"].fillna(0) / 165.0).clip(0, 1.0) * 0.40
        + (pool["recent_form"].fillna(0) / 45.0).clip(0, 1.0) * 0.20
    ) * 100.0

    # Lower economy & lower bowling strike rate = better score
    econ_norm = ((12.0 - pool["economy"].fillna(12.0)) / 6.0).clip(0, 1.0)
    bsr_norm = ((30.0 - pool["bowling_sr"].fillna(30.0)) / 20.0).clip(0, 1.0)
    wkt_norm = (pool["wickets"].fillna(0) / max_wkts).clip(0, 1.0)
    bowl_norm = (wkt_norm * 0.45 + econ_norm * 0.35 + bsr_norm * 0.20) * 100.0

    def _role_score(row):
        role = row.get("role", "Batter")
        b = bat_norm.loc[row.name]
        bw = bowl_norm.loc[row.name]
        if role == "Bowler":
            return round(float(bw), 1)
        if role == "All-Rounder":
            return round(float(0.5 * b + 0.5 * bw), 1)
        return round(float(b), 1)

    pool["base_score"] = pool.apply(_role_score, axis=1)

    # Role-aware matchup bonus helper (up to +12 pts for strong record vs opponent / at venue)
    def _compute_bonus(subset_df: pd.DataFrame) -> dict:
        if subset_df.empty:
            return {}
        grp = subset_df.groupby("player_id", as_index=False).agg(
            runs=("runs_scored", "sum"),
            balls=("balls_faced", "sum"),
            wkts=("wickets_taken", "sum"),
            bb=("balls_bowled", "sum"),
            rc=("runs_conceded", "sum"),
            m=("match_id", "nunique"),
        )
        bonuses = {}
        role_map = dict(zip(pool["player_id"], pool["role"]))
        for _, r in grp.iterrows():
            pid = r["player_id"]
            role = role_map.get(pid, "Batter")
            bat_b = 0.0
            if r["balls"] > 0:
                sr = r["runs"] * 100.0 / r["balls"]
                r_avg = r["runs"] / max(r["m"], 1)
                bat_b = min(12.0, (r_avg / 40.0) * 6.0 + (sr / 160.0) * 6.0)
            bowl_b = 0.0
            if r["bb"] > 0:
                econ = r["rc"] * 6.0 / r["bb"]
                w_pm = r["wkts"] / max(r["m"], 1)
                bowl_b = min(12.0, (w_pm / 2.0) * 7.0 + max(0.0, (10.0 - econ) / 4.0) * 5.0)
            if role == "Bowler":
                bonuses[pid] = round(bowl_b, 1)
            elif role == "All-Rounder":
                bonuses[pid] = round(0.5 * bat_b + 0.5 * bowl_b, 1)
            else:
                bonuses[pid] = round(bat_b, 1)
        return bonuses

    opp_map = {}
    if opponent_name and opponent_name != "ANY" and not pms.empty:
        opp_map = _compute_bonus(pms[pms["opponent"] == opponent_name])

    venue_map = {}
    if venue_name and venue_name != "ANY" and not pms.empty:
        venue_map = _compute_bonus(pms[pms["venue_name"] == venue_name])

    pool["opp_bonus"] = pool["player_id"].map(lambda pid: opp_map.get(pid, 0.0))
    pool["venue_bonus"] = pool["player_id"].map(lambda pid: venue_map.get(pid, 0.0))
    pool["suitability_score"] = (pool["base_score"] + pool["opp_bonus"] + pool["venue_bonus"]).round(1)

    locked_ids = set(pool[pool["player_name"].isin(set(locked_names or []))]["player_id"])
    excluded_ids = set(pool[pool["player_name"].isin(set(excluded_names or []))]["player_id"])

    selected_df, msg = optimize_playing_xi(
        pool,
        locked_ids=locked_ids,
        excluded_ids=excluded_ids,
        min_bowlers=5,
        max_overseas=4,
    )
    if selected_df.empty:
        return dmc.Alert(title="Optimization Infeasible", color="red", children=msg)

    bowlers_cnt = int(((selected_df["wickets"] >= 4) | (selected_df["role"].isin(["Bowler", "All-Rounder"]))).sum())
    overseas_cnt = int(selected_df["is_overseas"].fillna(0).astype(int).sum()) if "is_overseas" in selected_df.columns else 0
    avg_suit = round(float(selected_df["suitability_score"].mean()), 1)
    total_runs = int(selected_df["runs"].sum())

    matchup_ctx = []
    if opponent_name and opponent_name != "ANY":
        matchup_ctx.append(f"vs {opponent_name}")
    if venue_name and venue_name != "ANY":
        matchup_ctx.append(f"@ {venue_name}")
    ctx_str = " | ".join(matchup_ctx) if matchup_ctx else "All Opponents & Grounds"

    kpis = dmc.SimpleGrid(
        cols={"base": 2, "md": 4},
        spacing="md",
        mb="lg",
        children=[
            stat_card("Team Size", f"{len(selected_df)} / 11", "Unique players", "mdi:account-check", SUCCESS_GREEN),
            stat_card("Overseas Players", f"{overseas_cnt} / 4", "Max 4 foreign rule enforced", "mdi:airplane", ORANGE_CAP),
            stat_card("Bowling Options", f"{bowlers_cnt}", "Min 5 enforced", "mdi:baseball", PRIMARY_BLUE),
            stat_card("Avg Suitability", f"{avg_suit}", ctx_str[:32], "mdi:star", SUCCESS_GREEN),
        ],
    )

    fig_field = _build_field_formation(selected_df)
    fig_bar = px.bar(
        selected_df.sort_values("suitability_score"),
        x="suitability_score",
        y="player_name",
        orientation="h",
        color="role",
        text="suitability_score",
    )
    apply_sportiq_theme(fig_bar, f"Role-Aware + Matchup Score ({ctx_str[:34]})", height=420)

    def _stats_line(row):
        role = row.get("role", "Batter")
        if role == "Bowler":
            return f"Wkts: {int(row['wickets'])} | Econ: {row['economy'] or 'N/A'} | BSR: {row['bowling_sr'] or 'N/A'}"
        if role == "All-Rounder":
            return f"Runs: {int(row['runs'])} (SR {row['strike_rate'] or 'N/A'}) | Wkts: {int(row['wickets'])} (Econ {row['economy'] or 'N/A'})"
        return f"Runs: {int(row['runs'])} | Avg: {row['batting_avg'] or 'N/A'} | SR: {row['strike_rate'] or 'N/A'}"

    def _basis_label(row):
        role = row.get("role", "Batter")
        parts = [f"Base {row['base_score']}"]
        if opponent_name and opponent_name != "ANY":
            parts.append(f"Opp {row['opp_bonus']:+.1f}")
        if venue_name and venue_name != "ANY":
            parts.append(f"Ground {row['venue_bonus']:+.1f}")
        return f"{role} ({' | '.join(parts)})"

    cards = [
        dmc.Paper(
            style={**CARD_STYLE, "borderTop": f"3px solid {ORANGE_CAP if idx < 3 else PRIMARY_BLUE}"},
            children=[
                dmc.Group(
                    justify="space-between",
                    mb=4,
                    children=[
                        dmc.Group(
                            gap=4,
                            children=[
                                dmc.Badge(f"#{idx + 1}", color="indigo", size="xs"),
                                dmc.Badge("✈ OS", color="red", variant="filled", size="xs")
                                if int(row.get("is_overseas", 0) or 0) == 1
                                else None,
                            ],
                        ),
                        dmc.Badge(row.get("role", "Player"), color="orange", variant="light", size="xs"),
                    ],
                ),
                dmc.Text(row["player_name"], fw=700, size="md", c=DEEP_NAVY),
                dmc.Text(f"Total Score: {row['suitability_score']}", size="xs", fw=700, c=SUCCESS_GREEN, mt=4),
                dmc.Text(_basis_label(row), size="xs", c=PRIMARY_BLUE, mt=2),
                dmc.Text(_stats_line(row), size="xs", c=SECONDARY_TEXT, mt=2),
            ],
        )
        for idx, (_, row) in enumerate(selected_df.iterrows())
    ]

    return html.Div(
        children=[
            dmc.Alert(title=f"Smart Playing XI — {ctx_str}", color="green", mb="md", children=msg),
            kpis,
            dmc.Grid(
                mb="lg",
                children=[
                    dmc.GridCol(span={"base": 12, "md": 6}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(figure=fig_field, config={"displayModeBar": False}))),
                    dmc.GridCol(span={"base": 12, "md": 6}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(figure=fig_bar, config={"displayModeBar": False}))),
                ],
            ),
            dmc.SimpleGrid(cols={"base": 1, "sm": 2, "md": 4}, spacing="md", children=cards),
        ]
    )

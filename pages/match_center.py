"""Member 6 — Live Match Center, Replay & Ethics (Modules VIII, IX & X)."""
import dash_mantine_components as dmc
import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, State, callback, ctx, dcc, html

from components.explanation_drawer import explanation_card
from config import TRAINED_MODELS_DIR
from database.repositories import get_match_deliveries, get_matches_df
from simulation.cricket_engine import MatchState
from theme.colors import DEEP_NAVY, ORANGE_CAP, PRIMARY_BLUE, SECONDARY_TEXT, SUCCESS_GREEN, WHITE, WICKET_RED
from theme.component_styles import CARD_STYLE, SCOREBOARD_STYLE
from theme.typography import TABULAR_NUMS_STYLE
from visualization.chart_theme import apply_sportiq_theme


def _predict_win_prob(state: MatchState) -> float:
    path = TRAINED_MODELS_DIR / "logistic_regression.joblib"
    if state.target is None:
        return 50.0
    if state.runs >= state.target:
        return 100.0
    if state.is_finished:
        return 0.0
    if not path.exists():
        return 50.0
    bundle = joblib.load(path)
    X = pd.DataFrame(
        [
            {
                "runs_remaining": state.runs_remaining,
                "balls_remaining": max(state.balls_remaining, 1),
                "wickets_remaining": max(10 - state.wickets, 0),
                "crr": state.crr,
                "rrr": state.rrr or 0.0,
            }
        ]
    )
    return round(float(bundle["pipeline"].predict_proba(X[bundle["features"]])[0][1]) * 100.0, 1)


def _initial_sim_data() -> dict:
    return {
        "batting_team": "Mumbai Indians",
        "bowling_team": "Chennai Super Kings",
        "target": 180,
        "runs": 135,
        "wickets": 4,
        "legal_balls": 96,
        "extras": 6,
        "recent_events": ["1", "4", "0", "6", "W", "1"],
        "is_finished": False,
        "result_text": "",
        "history": [],
    }


def layout(selected_season: str = "ALL"):
    matches = get_matches_df()
    if selected_season != "ALL" and not matches.empty:
        recent_matches = matches[matches["season_id"] == selected_season].sort_values("match_date", ascending=False).head(30)
    else:
        recent_matches = matches.sort_values("match_date", ascending=False).head(30) if not matches.empty else pd.DataFrame()
    default_mid = str(recent_matches["match_id"].iloc[0]) if not recent_matches.empty else ""

    return html.Div(
        children=[
            dcc.Store(id="mc-sim-store", data=_initial_sim_data()),
            dmc.Group(
                justify="space-between",
                mb="md",
                wrap="wrap",
                children=[
                    html.Div(
                        children=[
                            dmc.Badge("MEMBER 6 | MODULES VIII, IX & X", color="indigo", variant="light", mb=4),
                            dmc.Title("Live Match Center — Replay, Simulate & Stay Fair", order=2, c=DEEP_NAVY),
                            dmc.Text(
                                "Play the next ball yourself, replay real IPL matches with worm & Manhattan charts, and test AI fairness.",
                                size="sm",
                                c=SECONDARY_TEXT,
                            ),
                        ]
                    ),
                    dmc.Badge("SIMULATOR + REPLAY + ETHICS", color="orange", variant="filled"),
                ],
            ),
            dmc.Tabs(
                value="sim",
                variant="pills",
                mb="lg",
                children=[
                    dmc.TabsList(
                        mb="md",
                        children=[
                            dmc.TabsTab("Live What-If Simulator", value="sim"),
                            dmc.TabsTab("Historical Match Replay", value="replay"),
                            dmc.TabsTab("Ethics & Fairness Lab", value="ethics"),
                        ],
                    ),
                    # TAB 1: WHAT-IF SIMULATOR
                    dmc.TabsPanel(
                        value="sim",
                        children=[
                            dmc.Paper(style=SCOREBOARD_STYLE, mb="md", children=html.Div(id="mc-scoreboard-display")),
                            dmc.Grid(
                                children=[
                                    dmc.GridCol(
                                        span={"base": 12, "md": 7},
                                        children=dmc.Paper(
                                            style=CARD_STYLE,
                                            children=[
                                                dmc.Title("Control the Next Delivery!", order=4, mb="xs", c=DEEP_NAVY),
                                                dmc.Text("Every button updates the scoreboard, overs (19.5 → 20.0), and ML win probability live.", size="xs", c=SECONDARY_TEXT, mb="md"),
                                                dmc.Group(
                                                    gap="sm",
                                                    wrap="wrap",
                                                    children=[
                                                        dmc.Button("0", id="sim-btn-0", variant="outline", radius="xl", size="md"),
                                                        dmc.Button("1", id="sim-btn-1", variant="outline", radius="xl", size="md"),
                                                        dmc.Button("2", id="sim-btn-2", variant="outline", radius="xl", size="md"),
                                                        dmc.Button("4 FOUR", id="sim-btn-4", color="indigo", radius="xl", size="md"),
                                                        dmc.Button("6 SIX", id="sim-btn-6", color="orange", radius="xl", size="md"),
                                                        dmc.Button("WICKET", id="sim-btn-w", color="red", radius="xl", size="md"),
                                                        dmc.Button("WIDE", id="sim-btn-wd", color="yellow", variant="light", radius="xl", size="md"),
                                                        dmc.Button("UNDO", id="sim-btn-undo", color="gray", variant="light", radius="xl", size="md"),
                                                        dmc.Button("RESET", id="sim-btn-reset", color="gray", variant="subtle", radius="xl", size="md"),
                                                    ],
                                                ),
                                            ],
                                        ),
                                    ),
                                    dmc.GridCol(
                                        span={"base": 12, "md": 5},
                                        children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(id="mc-win-prob-gauge", config={"displayModeBar": False})),
                                    ),
                                ],
                            ),
                        ],
                    ),
                    # TAB 2: HISTORICAL MATCH REPLAY
                    dmc.TabsPanel(
                        value="replay",
                        children=[
                            dmc.Paper(
                                style=CARD_STYLE,
                                mb="md",
                                children=[
                                    dmc.Select(
                                        id="mc-replay-match-select",
                                        label="Select Real IPL Match to Replay",
                                        data=[
                                            {"value": str(r["match_id"]), "label": f"{r['match_date']} | {r['team1']} vs {r['team2']} — Winner: {r['winner']}"}
                                            for _, r in recent_matches.iterrows()
                                        ],
                                        value=default_mid,
                                        searchable=True,
                                    )
                                ],
                            ),
                            dmc.Grid(
                                children=[
                                    dmc.GridCol(span={"base": 12, "md": 6}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(id="mc-worm-chart", config={"displayModeBar": False}))),
                                    dmc.GridCol(span={"base": 12, "md": 6}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(id="mc-manhattan-chart", config={"displayModeBar": False}))),
                                ],
                            ),
                        ],
                    ),
                    # TAB 3: ETHICS & FAIRNESS LAB
                    dmc.TabsPanel(
                        value="ethics",
                        children=[
                            explanation_card(
                                title="Five Cs & Sample-Size Fairness",
                                simple_text="If a brand-new player scores 100 runs in 2 matches (avg 50), is it fair to say they are better than a legend who played 150 matches (avg 42)? No! We shrink small samples toward the league average to be fair.",
                                technical_text="Bayesian shrinkage prevents small-sample variance from dominating player rankings, ensuring Consent, Clarity, Consistency, Control, and Consequences are respected.",
                                formula="Shrunk Avg = (n · player_avg + m · league_avg) / (n + m)",
                                cricket_example="With prior weight m = 10 matches, a rookie's 2-match average of 50 shrinks gently toward the league average (~27), while a 150-match veteran barely moves.",
                            ),
                            dmc.Paper(
                                style=CARD_STYLE,
                                children=[
                                    dmc.Text("Adjust Shrinkage Weight (Prior Matches m)", size="xs", fw=600, mb="xs"),
                                    dmc.Slider(id="mc-shrinkage-m", min=0, max=30, value=10, marks=[{"value": v, "label": str(v)} for v in [0, 5, 10, 20, 30]], mb="md"),
                                    dcc.Graph(id="mc-ethics-chart", config={"displayModeBar": False}),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
        ]
    )


@callback(
    Output("mc-sim-store", "data"),
    Input("sim-btn-0", "n_clicks"),
    Input("sim-btn-1", "n_clicks"),
    Input("sim-btn-2", "n_clicks"),
    Input("sim-btn-4", "n_clicks"),
    Input("sim-btn-6", "n_clicks"),
    Input("sim-btn-w", "n_clicks"),
    Input("sim-btn-wd", "n_clicks"),
    Input("sim-btn-undo", "n_clicks"),
    Input("sim-btn-reset", "n_clicks"),
    State("mc-sim-store", "data"),
    prevent_initial_call=True,
)
def update_sim_state(_0, _1, _2, _4, _6, _w, _wd, _undo, _reset, data: dict):
    tid = ctx.triggered_id
    if tid == "sim-btn-reset":
        return _initial_sim_data()

    state = MatchState(
        batting_team=data["batting_team"],
        bowling_team=data["bowling_team"],
        target=data["target"],
        runs=data["runs"],
        wickets=data["wickets"],
        legal_balls=data["legal_balls"],
        extras=data["extras"],
        recent_events=list(data["recent_events"]),
        is_finished=data["is_finished"],
        result_text=data["result_text"],
        history=list(data.get("history", [])),
    )

    if tid == "sim-btn-undo":
        state.undo()
    elif tid == "sim-btn-0":
        state.apply_delivery(0)
    elif tid == "sim-btn-1":
        state.apply_delivery(1)
    elif tid == "sim-btn-2":
        state.apply_delivery(2)
    elif tid == "sim-btn-4":
        state.apply_delivery(4)
    elif tid == "sim-btn-6":
        state.apply_delivery(6)
    elif tid == "sim-btn-w":
        state.apply_delivery(0, is_wicket=True)
    elif tid == "sim-btn-wd":
        state.apply_delivery(0, is_wide=True)

    return {
        "batting_team": state.batting_team,
        "bowling_team": state.bowling_team,
        "target": state.target,
        "runs": state.runs,
        "wickets": state.wickets,
        "legal_balls": state.legal_balls,
        "extras": state.extras,
        "recent_events": state.recent_events,
        "is_finished": state.is_finished,
        "result_text": state.result_text,
        "history": state.history,
    }


@callback(
    Output("mc-scoreboard-display", "children"),
    Output("mc-win-prob-gauge", "figure"),
    Input("mc-sim-store", "data"),
)
def render_scoreboard(data: dict):
    state = MatchState(
        batting_team=data["batting_team"],
        bowling_team=data["bowling_team"],
        target=data["target"],
        runs=data["runs"],
        wickets=data["wickets"],
        legal_balls=data["legal_balls"],
        extras=data["extras"],
        recent_events=list(data["recent_events"]),
        is_finished=data["is_finished"],
        result_text=data["result_text"],
    )
    prob = _predict_win_prob(state)

    board = dmc.Grid(
        align="center",
        children=[
            dmc.GridCol(
                span={"base": 12, "md": 5},
                children=[
                    dmc.Badge("SIMULATED SCENARIO", color="orange", mb=6),
                    dmc.Text(f"{state.batting_team} vs {state.bowling_team}", size="lg", fw=700, c="#DDE5F3"),
                    dmc.Text(
                        f"{state.runs}/{state.wickets} ({state.overs_str} ov)",
                        style={"fontSize": "clamp(2rem, 3.5vw, 3.2rem)", "fontWeight": 800, **TABULAR_NUMS_STYLE},
                        c=WHITE,
                    ),
                ],
            ),
            dmc.GridCol(
                span={"base": 12, "md": 4},
                children=[
                    dmc.Text(f"Target: {state.target} | Need {state.runs_remaining} off {state.balls_remaining} balls", size="sm", fw=600, c="#DDE5F3"),
                    dmc.Text(f"CRR: {state.crr} | RRR: {state.rrr if state.rrr is not None else 'N/A'}", size="sm", c="#BCC8E0", mt=4),
                    dmc.Text(state.result_text, size="md", fw=700, c=ORANGE_CAP, mt=6) if state.is_finished else None,
                ],
            ),
            dmc.GridCol(
                span={"base": 12, "md": 3},
                children=[
                    dmc.Text("Recent Balls", size="xs", c="#BCC8E0", mb=4),
                    dmc.Group(
                        gap=6,
                        children=[
                            dmc.Badge(ev, color="red" if ev == "W" else ("orange" if ev in ("4", "6") else "gray"), variant="filled")
                            for ev in state.recent_events[-6:]
                        ],
                    ),
                ],
            ),
        ],
    )

    gauge = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=prob,
            number={"suffix": "%", "font": {"size": 34, "color": DEEP_NAVY}},
            title={"text": f"{state.batting_team} Win Probability", "font": {"size": 13, "color": SECONDARY_TEXT}},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": SUCCESS_GREEN if prob >= 55 else (ORANGE_CAP if prob >= 35 else WICKET_RED)},
                "steps": [
                    {"range": [0, 35], "color": "#FEE2E2"},
                    {"range": [35, 65], "color": "#FEF3C7"},
                    {"range": [65, 100], "color": "#DCFCE7"},
                ],
            },
        )
    )
    gauge.update_layout(height=200, margin={"l": 20, "r": 20, "t": 36, "b": 10}, paper_bgcolor=WHITE)
    return board, gauge


@callback(
    Output("mc-worm-chart", "figure"),
    Output("mc-manhattan-chart", "figure"),
    Input("mc-replay-match-select", "value"),
)
def update_replay_charts(match_id: str):
    if not match_id:
        return go.Figure(), go.Figure()
    deliv = get_match_deliveries(match_id)
    if deliv.empty:
        return go.Figure(), go.Figure()
    deliv = deliv[deliv["innings_number"] <= 2].copy()
    over_agg = deliv.groupby(["innings_number", "batting_team", "over_number"], as_index=False).agg(
        runs=("runs_total", "sum"),
        wickets=("is_wicket", "sum"),
    )
    over_agg["over"] = over_agg["over_number"] + 1
    over_agg["cum_runs"] = over_agg.groupby("innings_number")["runs"].cumsum()

    fig_worm = px.line(over_agg, x="over", y="cum_runs", color="batting_team", markers=True)
    apply_sportiq_theme(fig_worm, "Innings Worm Graph (Cumulative Runs vs Over)", height=340)

    fig_man = px.bar(over_agg, x="over", y="runs", color="batting_team", barmode="group")
    apply_sportiq_theme(fig_man, "Manhattan Chart (Runs Scored Per Over)", height=340)
    return fig_worm, fig_man


@callback(
    Output("mc-ethics-chart", "figure"),
    Input("mc-shrinkage-m", "value"),
)
def update_ethics_chart(m: int):
    league_avg = 27.0
    rookie_n, rookie_raw = 2, 50.0
    vet_n, vet_raw = 150, 42.0
    rookie_shrunk = round((rookie_n * rookie_raw + m * league_avg) / (rookie_n + m), 1)
    vet_shrunk = round((vet_n * vet_raw + m * league_avg) / (vet_n + m), 1)

    df = pd.DataFrame(
        {
            "Player": ["Rookie (2 matches)", "Veteran (150 matches)"] * 2,
            "Metric": ["Raw Average", "Raw Average", "Fair Shrunk Average", "Fair Shrunk Average"],
            "Average": [rookie_raw, vet_raw, rookie_shrunk, vet_shrunk],
        }
    )
    fig = px.bar(df, x="Player", y="Average", color="Metric", barmode="group", text="Average")
    return apply_sportiq_theme(fig, f"Sample-Size Fairness Effect (Prior Weight m = {m})", height=320)

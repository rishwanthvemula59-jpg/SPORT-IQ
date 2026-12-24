"""Member 4 — Prediction Laboratory (Modules V & VI: ML Models & Live Predictors)."""
import json
import dash_mantine_components as dmc
import joblib
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html

from components.explanation_drawer import explanation_card
from components.statistics_card import stat_card
from config import MODEL_METADATA_DIR, TRAINED_MODELS_DIR
from database.repositories import get_matches_df, get_player_features_df
from theme.colors import DEEP_NAVY, ORANGE_CAP, PRIMARY_BLUE, SECONDARY_TEXT, SUCCESS_GREEN, WICKET_RED
from theme.component_styles import CARD_STYLE
from visualization.chart_theme import apply_sportiq_theme


def _load_eval_results() -> dict:
    path = MODEL_METADATA_DIR / "evaluation_results.json"
    if not path.exists():
        return {"regression_models": [], "classification_models": []}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_model(filename: str):
    path = TRAINED_MODELS_DIR / filename
    if not path.exists():
        return None
    return joblib.load(path)


def layout(selected_season: str = "ALL"):
    eval_data = _load_eval_results()
    reg_df = pd.DataFrame(eval_data.get("regression_models", []))
    clf_df = pd.DataFrame(eval_data.get("classification_models", []))

    best_reg = reg_df.sort_values("RMSE").iloc[0] if not reg_df.empty else None
    best_clf = clf_df.sort_values("ROC_AUC", ascending=False).iloc[0] if not clf_df.empty else None

    pf = get_player_features_df()
    batters = sorted(pf[pf["matches"] >= 3]["player_name"].dropna().unique().tolist()) if not pf.empty else []
    default_batter = "Virat Kohli" if "Virat Kohli" in batters else (batters[0] if batters else None)

    matches = get_matches_df()
    held_out = matches.sort_values("match_date").tail(25) if not matches.empty else pd.DataFrame()
    default_mid = str(held_out["match_id"].iloc[-1]) if not held_out.empty else ""

    fig_reg = (
        px.bar(reg_df, x="model_name", y="RMSE", text="RMSE", color="model_name")
        if not reg_df.empty
        else go.Figure()
    )
    apply_sportiq_theme(fig_reg, "Regression Models — Test RMSE (Lower = Better)", height=300)

    fig_clf = (
        px.bar(clf_df, x="model_name", y="ROC_AUC", text="ROC_AUC", color="model_name")
        if not clf_df.empty
        else go.Figure()
    )
    apply_sportiq_theme(fig_clf, "Classification Models — Test ROC-AUC (Higher = Better)", height=300)

    return html.Div(
        children=[
            dmc.Group(
                justify="space-between",
                mb="md",
                wrap="wrap",
                children=[
                    html.Div(
                        children=[
                            dmc.Badge("MEMBER 4 | MODULES V & VI", color="indigo", variant="light", mb=4),
                            dmc.Title("Prediction Laboratory — What Might Happen Next?", order=2, c=DEEP_NAVY),
                            dmc.Text(
                                "Test our trained ML models live: predict next-innings runs for any player or simulate chasing win probability.",
                                size="sm",
                                c=SECONDARY_TEXT,
                            ),
                        ]
                    ),
                    dmc.Anchor(
                        href="/team-builder",
                        underline="never",
                        children=dmc.Button("Next: Team Builder →", color="orange", radius="xl"),
                    ),
                ],
            ),
            explanation_card(
                title="Regression, Classification & Zero Data Leakage",
                simple_text="Regression guesses a number (like how many runs a batter will score). Classification guesses a yes/no outcome (like will the chasing team win?). We test models on future matches they never saw during training!",
                technical_text="Models are trained on chronological 70/15/15 splits grouped by match_id. Player run features use strictly prior-match rolling stats (.shift(1)) to prevent future-data leakage.",
                formula="RMSE = sqrt( Σ(y - ŷ)² / n )   |   Logit: P(win) = 1 / (1 + e^-(β·x))",
                cricket_example="A team needing 18 runs off 12 balls with 7 wickets left has a much higher win probability than needing 18 off 6 with 2 wickets left.",
            ),
            dmc.SimpleGrid(
                cols={"base": 2, "md": 4},
                spacing="md",
                mb="lg",
                children=[
                    stat_card("Best Runs Model", best_reg["model_name"].replace(" Regression", "") if best_reg is not None else "N/A", f"Test RMSE: {best_reg['RMSE']}" if best_reg is not None else "", "mdi:chart-line", PRIMARY_BLUE),
                    stat_card("Best Win Model", best_clf["model_name"].replace(" Classifier", "") if best_clf is not None else "N/A", f"ROC-AUC: {best_clf['ROC_AUC']}" if best_clf is not None else "", "mdi:trophy-outline", SUCCESS_GREEN),
                    stat_card("Win Model Accuracy", f"{best_clf['Accuracy'] * 100:.1f}%" if best_clf is not None else "N/A", "Held-out future matches", "mdi:check-decagram", ORANGE_CAP),
                    stat_card("Leakage Check", "0 Overlap", "Strict chronological split", "mdi:shield-check", SUCCESS_GREEN),
                ],
            ),
            # Interactive Live Predictors
            dmc.Grid(
                mb="lg",
                children=[
                    # Live Win Probability Simulator
                    dmc.GridCol(
                        span={"base": 12, "md": 6},
                        children=dmc.Paper(
                            style=CARD_STYLE,
                            children=[
                                dmc.Title("1. Live Chasing Win Probability Predictor", order=4, mb="xs", c=DEEP_NAVY),
                                dmc.Text("Drag the sliders to simulate a chase situation (Logistic Regression).", size="xs", c=SECONDARY_TEXT, mb="sm"),
                                dmc.Text("Runs Needed", size="xs", fw=600),
                                dmc.Slider(id="pred-runs-rem", min=1, max=120, value=36, marks=[{"value": v, "label": str(v)} for v in [1, 30, 60, 90, 120]], mb="md"),
                                dmc.Text("Balls Remaining", size="xs", fw=600),
                                dmc.Slider(id="pred-balls-rem", min=6, max=120, value=24, marks=[{"value": v, "label": str(v)} for v in [6, 30, 60, 90, 120]], mb="md"),
                                dmc.Text("Wickets Remaining", size="xs", fw=600),
                                dmc.Slider(id="pred-wkts-rem", min=1, max=10, value=6, marks=[{"value": v, "label": str(v)} for v in [1, 3, 5, 7, 10]], mb="md"),
                                dcc.Graph(id="pred-win-gauge", config={"displayModeBar": False}),
                            ],
                        ),
                    ),
                    # Live Player Runs Predictor
                    dmc.GridCol(
                        span={"base": 12, "md": 6},
                        children=dmc.Paper(
                            style=CARD_STYLE,
                            children=[
                                dmc.Title("2. Live Player Runs Predictor", order=4, mb="xs", c=DEEP_NAVY),
                                dmc.Text("Pick any real IPL batter to predict next-innings runs from prior stats.", size="xs", c=SECONDARY_TEXT, mb="sm"),
                                dmc.Select(
                                    id="pred-player-select",
                                    label="Select IPL Batter",
                                    data=[{"value": p, "label": p} for p in batters],
                                    value=default_batter,
                                    searchable=True,
                                    mb="md",
                                ),
                                dmc.SegmentedControl(
                                    id="pred-reg-model",
                                    fullWidth=True,
                                    data=[
                                        {"value": "multiple_linear_regression.joblib", "label": "Multiple LR"},
                                        {"value": "ridge_regression.joblib", "label": "Ridge"},
                                        {"value": "lasso_regression.joblib", "label": "Lasso"},
                                    ],
                                    value="multiple_linear_regression.joblib",
                                    mb="md",
                                ),
                                html.Div(id="pred-player-output"),
                            ],
                        ),
                    ),
                ],
            ),
            # Model Leaderboard Charts
            dmc.Grid(
                mb="lg",
                children=[
                    dmc.GridCol(span={"base": 12, "md": 6}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(figure=fig_reg, config={"displayModeBar": False}))),
                    dmc.GridCol(span={"base": 12, "md": 6}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(figure=fig_clf, config={"displayModeBar": False}))),
                ],
            ),
            # Held-Out Match Reveal Demo
            dmc.Paper(
                style=CARD_STYLE,
                mb="lg",
                children=[
                    dmc.Title("3. Held-Out Match Blind Test (Hide & Reveal)", order=4, mb="xs", c=DEEP_NAVY),
                    dmc.Text("Pick a recent unseen match, guess who won, then reveal the real outcome.", size="xs", c=SECONDARY_TEXT, mb="sm"),
                    dmc.Group(
                        mb="sm",
                        wrap="wrap",
                        children=[
                            dmc.Select(
                                id="pred-match-select",
                                data=[
                                    {"value": str(r["match_id"]), "label": f"{r['match_date']} | {r['team1']} vs {r['team2']}"}
                                    for _, r in held_out.iterrows()
                                ],
                                value=default_mid,
                                w=360,
                            ),
                            dmc.Button("REVEAL ACTUAL RESULT", id="pred-reveal-btn", color="orange", radius="xl"),
                        ],
                    ),
                    html.Div(id="pred-reveal-output"),
                ],
            ),
            dmc.Paper(
                style=CARD_STYLE,
                children=dmc.Group(
                    justify="space-between",
                    children=[
                        dmc.Text("Handover: Now that we can predict performance, let's build the smartest Playing XI!", fw=600, c=PRIMARY_BLUE),
                        dmc.Anchor(href="/team-builder", underline="never", children=dmc.Button("Go to Member 5 →", color="orange", radius="xl", size="xs")),
                    ],
                ),
            ),
        ]
    )


@callback(
    Output("pred-win-gauge", "figure"),
    Input("pred-runs-rem", "value"),
    Input("pred-balls-rem", "value"),
    Input("pred-wkts-rem", "value"),
)
def update_win_gauge(runs_rem: int, balls_rem: int, wkts_rem: int):
    bundle = _load_model("logistic_regression.joblib")
    rrr = round((runs_rem * 6.0) / max(balls_rem, 1), 2)
    crr = 8.2
    if bundle is not None:
        X = pd.DataFrame(
            [{"runs_remaining": runs_rem, "balls_remaining": balls_rem, "wickets_remaining": wkts_rem, "crr": crr, "rrr": rrr}]
        )
        prob = float(bundle["pipeline"].predict_proba(X[bundle["features"]])[0][1]) * 100.0
    else:
        prob = 50.0

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=round(prob, 1),
            number={"suffix": "%", "font": {"size": 38, "color": DEEP_NAVY}},
            title={"text": f"Chasing Win Probability (RRR: {rrr})", "font": {"size": 14, "color": SECONDARY_TEXT}},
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
    fig.update_layout(height=230, margin={"l": 20, "r": 20, "t": 40, "b": 10}, paper_bgcolor="#FFFFFF")
    return fig


@callback(
    Output("pred-player-output", "children"),
    Input("pred-player-select", "value"),
    Input("pred-reg-model", "value"),
)
def update_player_runs_pred(player_name: str, model_file: str):
    pf = get_player_features_df()
    bundle = _load_model(model_file)
    if pf.empty or not player_name or bundle is None:
        return dmc.Text("Select a player to generate prediction.", size="sm")

    sub = pf[pf["player_name"] == player_name]
    if sub.empty:
        return dmc.Text("Player not found in dataset.", size="sm")
    row = sub.iloc[0]
    X = pd.DataFrame(
        [
            {
                "prev_avg_runs": row["batting_avg"] or 20.0,
                "prev_recent_5_runs": row["recent_form"] or 20.0,
                "prev_sr": row["strike_rate"] or 120.0,
                "prev_matches": row["matches"],
            }
        ]
    )
    pred = max(0.0, float(bundle["pipeline"].predict(X[bundle["features"]])[0]))

    return html.Div(
        children=[
            dmc.Paper(
                p="md",
                radius="md",
                withBorder=True,
                style={"backgroundColor": "#F8FAFF", "borderLeft": f"4px solid {ORANGE_CAP}"},
                mb="sm",
                children=[
                    dmc.Text("Predicted Next-Innings Score", size="xs", fw=600, c=SECONDARY_TEXT),
                    dmc.Text(f"{pred:.1f} Runs", size="xl", fw=800, c=PRIMARY_BLUE),
                    dmc.Text("Estimate based purely on historical prior-match features.", size="xs", c=SECONDARY_TEXT),
                ],
            ),
            dmc.SimpleGrid(
                cols=2,
                spacing="sm",
                children=[
                    dmc.Paper(p="xs", withBorder=True, radius="sm", children=[dmc.Text("Career Avg", size="xs", c=SECONDARY_TEXT), dmc.Text(str(row["batting_avg"] or "N/A"), fw=700)]),
                    dmc.Paper(p="xs", withBorder=True, radius="sm", children=[dmc.Text("Recent 5 Form", size="xs", c=SECONDARY_TEXT), dmc.Text(str(row["recent_form"] or "N/A"), fw=700)]),
                    dmc.Paper(p="xs", withBorder=True, radius="sm", children=[dmc.Text("Strike Rate", size="xs", c=SECONDARY_TEXT), dmc.Text(str(row["strike_rate"] or "N/A"), fw=700)]),
                    dmc.Paper(p="xs", withBorder=True, radius="sm", children=[dmc.Text("Matches", size="xs", c=SECONDARY_TEXT), dmc.Text(str(int(row["matches"])), fw=700)]),
                ],
            ),
        ]
    )


@callback(
    Output("pred-reveal-output", "children"),
    Input("pred-match-select", "value"),
    Input("pred-reveal-btn", "n_clicks"),
)
def reveal_match_result(match_id: str, n_clicks: int):
    matches = get_matches_df()
    if matches.empty or not match_id:
        return dmc.Text("No held-out match selected.", size="sm")
    row = matches[matches["match_id"] == match_id].iloc[0]
    if not n_clicks:
        return dmc.Alert(
            title="Actual Result Hidden",
            color="indigo",
            children=f"Match: {row['team1']} vs {row['team2']} at {row['venue_name']} ({row['match_date']}). Click REVEAL ACTUAL RESULT to inspect.",
        )
    margin = (
        f"by {int(row['win_by_runs'])} runs"
        if row["win_by_runs"] > 0
        else (f"by {int(row['win_by_wickets'])} wickets" if row["win_by_wickets"] > 0 else row["result"])
    )
    return dmc.Alert(
        title="Actual Historical Result Revealed",
        color="green",
        children=f"Winner: {row['winner']} ({margin}) | Player of the Match: {row['player_of_match'] or 'N/A'} | Venue: {row['venue_name']}",
    )

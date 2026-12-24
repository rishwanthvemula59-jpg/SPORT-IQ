"""Member 1 — Data Laboratory (Modules I & II) — Redesigned for clarity."""
import json
import dash_mantine_components as dmc
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html
from dash_iconify import DashIconify
from sklearn.preprocessing import MinMaxScaler, RobustScaler, StandardScaler

from components.explanation_drawer import explanation_card
from components.statistics_card import stat_card
from database.repositories import (
    get_data_quality_report,
    get_dataset_summary,
    get_match_deliveries,
    get_matches_df,
    get_player_season_stats_df,
)
from theme.colors import (
    DEEP_NAVY,
    ORANGE_CAP,
    PRIMARY_BLUE,
    SECONDARY_TEXT,
    SUCCESS_GREEN,
    WHITE,
    WICKET_RED,
)
from theme.component_styles import CARD_STYLE
from visualization.chart_theme import apply_sportiq_theme


def _build_table(df: pd.DataFrame, max_rows: int = 12):
    if df.empty:
        return dmc.Alert("No deliveries match this filter.", color="indigo", variant="light")
    rows = df.head(max_rows)
    return html.Div(
        style={"overflowX": "auto"},
        children=dmc.Table(
            striped=True,
            highlightOnHover=True,
            withTableBorder=True,
            withColumnBorders=True,
            fz="sm",
            children=[
                dmc.TableThead(dmc.TableTr([dmc.TableTh(c) for c in rows.columns])),
                dmc.TableTbody(
                    [
                        dmc.TableTr([dmc.TableTd(str(v)) for v in row])
                        for row in rows.itertuples(index=False, name=None)
                    ]
                ),
            ],
        ),
    )


def _pipeline_step(num: str, title: str, desc: str, icon: str, color: str):
    return dmc.Paper(
        style={**CARD_STYLE, "borderLeft": f"4px solid {color}", "padding": "14px 16px"},
        children=[
            dmc.Group(
                justify="space-between",
                mb=4,
                children=[
                    dmc.Badge(f"STEP {num}", color="indigo", variant="light", size="xs"),
                    DashIconify(icon=icon, width=20, color=color),
                ],
            ),
            dmc.Text(title, fw=700, size="sm", c=DEEP_NAVY),
            dmc.Text(desc, size="xs", c=SECONDARY_TEXT, mt=2),
        ],
    )


def layout(selected_season: str = "ALL"):
    summary = get_dataset_summary()
    qr = get_data_quality_report()
    matches = get_matches_df()
    matches_view = (
        matches.sort_values("match_date", ascending=False)
        if not matches.empty
        else pd.DataFrame()
    )
    sample_match_id = str(matches_view["match_id"].iloc[0]) if not matches_view.empty else ""

    # Data types reference table (real IPL 2026 examples)
    dtypes_df = pd.DataFrame(
        [
            ("Numerical", "runs_batter, legal_ball_number", "0, 1, 4, 6 | 119 balls", "Used for averages & ML"),
            ("Categorical", "batting_team, venue_name, wicket_kind", "RCB, MI, caught, bowled", "Grouping & comparisons"),
            ("Boolean", "is_wicket", "True / False (1 / 0)", "Counting dismissals"),
            ("Date", "match_date", "2026-05-25", "Chronological splits"),
            ("Semi-Structured JSON", "Cricsheet match file", "{\"runs\": {\"batter\": 4}}", "Raw source format"),
        ],
        columns=["Data Type", "Column / Field", "IPL 2026 Example", "Why It Matters"],
    )

    return html.Div(
        children=[
            # Header
            dmc.Group(
                justify="space-between",
                mb="md",
                wrap="wrap",
                children=[
                    html.Div(
                        children=[
                            dmc.Badge("MEMBER 1 | MODULES I & II", color="indigo", variant="light", mb=4),
                            dmc.Title("Data Laboratory — From Raw JSON to Clean Stats", order=2, c=DEEP_NAVY),
                            dmc.Text(
                                "See how all 74 authentic IPL 2026 matches are collected, cleaned, verified, and normalized.",
                                size="sm",
                                c=SECONDARY_TEXT,
                            ),
                        ]
                    ),
                    dmc.Anchor(
                        href="/player-analytics",
                        underline="never",
                        children=dmc.Button("Next: Player Analytics →", color="orange", radius="xl"),
                    ),
                ],
            ),
            # 4-Step Visual Pipeline
            dmc.SimpleGrid(
                cols={"base": 1, "sm": 2, "md": 4},
                spacing="md",
                mb="md",
                children=[
                    _pipeline_step("1", "Raw JSON Archive", f"{summary.get('matches_count', 0)} Cricsheet files", "mdi:zip-box-outline", PRIMARY_BLUE),
                    _pipeline_step("2", "Parse & Extract", f"{summary.get('deliveries_count', 0):,} deliveries", "mdi:code-json", ORANGE_CAP),
                    _pipeline_step("3", "Clean & Verify", f"{qr.get('duplicate_deliveries', 0)} duplicates found", "mdi:check-decagram", SUCCESS_GREEN),
                    _pipeline_step("4", "Analytics Ready", "SQLite + Parquet tables", "mdi:database-check", PRIMARY_BLUE),
                ],
            ),
            explanation_card(
                title="Why Clean & Normalize Cricket Data?",
                simple_text="Imagine cleaning a toy box before playing—removing duplicates and fixing broken labels. Normalization puts big numbers (Runs: 600+) and small numbers (Wickets: 20+) on the same ruler so we can compare them fairly!",
                technical_text="Composite delivery keys (match_id, innings_number, over_number, ball_number) protect legitimate repeated scores from being deleted. Feature scalers align distributions before distance-based ML (PCA, K-Means).",
                formula="MinMax: x' = (x - min)/(max - min)   |   Standard: z = (x - μ)/σ   |   Robust: (x - Q2)/IQR",
                cricket_example="After Min-Max scaling, the top run scorer and top wicket taker both score 1.00!",
            ),
            # Clean 3-Tab Layout
            dmc.Tabs(
                value="inspect",
                variant="pills",
                mb="lg",
                children=[
                    dmc.TabsList(
                        mb="md",
                        children=[
                            dmc.TabsTab("1. Inspect Match Data", value="inspect", leftSection=DashIconify(icon="mdi:table-search", width=16)),
                            dmc.TabsTab("2. Normalization Lab (Before vs After)", value="scale", leftSection=DashIconify(icon="mdi:scale-balance", width=16)),
                            dmc.TabsTab("3. Data Quality & Types", value="quality", leftSection=DashIconify(icon="mdi:shield-check", width=16)),
                        ],
                    ),
                    # TAB 1: INSPECT MATCH DATA
                    dmc.TabsPanel(
                        value="inspect",
                        children=[
                            dmc.Paper(
                                style=CARD_STYLE,
                                mb="md",
                                children=dmc.Grid(
                                    align="end",
                                    children=[
                                        dmc.GridCol(
                                            span={"base": 12, "md": 6},
                                            children=dmc.Select(
                                                id="datalab-match-select",
                                                label="Pick an IPL 2026 Match",
                                                data=[
                                                    {"value": str(r["match_id"]), "label": f"{r['match_date']} | {r['team1']} vs {r['team2']}"}
                                                    for _, r in matches_view.iterrows()
                                                ],
                                                value=sample_match_id,
                                                searchable=True,
                                            ),
                                        ),
                                        dmc.GridCol(
                                            span={"base": 12, "md": 6},
                                            children=html.Div(
                                                children=[
                                                    dmc.Text("Filter Deliveries by Outcome", size="xs", fw=600, mb=6),
                                                    dmc.SegmentedControl(
                                                        id="datalab-filter-select",
                                                        fullWidth=True,
                                                        data=[
                                                            {"value": "ALL", "label": "All Balls"},
                                                            {"value": "BOUNDARY", "label": "4s & 6s"},
                                                            {"value": "WICKET", "label": "Wickets"},
                                                            {"value": "DOT", "label": "Dots"},
                                                            {"value": "EXTRA", "label": "Extras"},
                                                        ],
                                                        value="ALL",
                                                    ),
                                                ]
                                            ),
                                        ),
                                    ],
                                ),
                            ),
                            html.Div(id="datalab-match-kpis"),
                            dmc.Grid(
                                mb="md",
                                children=[
                                    dmc.GridCol(span={"base": 12, "md": 7}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(id="datalab-outcome-chart", config={"displayModeBar": False}))),
                                    dmc.GridCol(span={"base": 12, "md": 5}, children=dmc.Paper(style=CARD_STYLE, children=html.Div(id="datalab-json-preview"))),
                                ],
                            ),
                            dmc.Paper(
                                style=CARD_STYLE,
                                children=html.Div(id="datalab-table-preview"),
                            ),
                        ],
                    ),
                    # TAB 2: NORMALIZATION LAB (SIDE BY SIDE BEFORE vs AFTER)
                    dmc.TabsPanel(
                        value="scale",
                        children=[
                            dmc.Paper(
                                style=CARD_STYLE,
                                mb="md",
                                children=dmc.Group(
                                    justify="space-between",
                                    wrap="wrap",
                                    children=[
                                        html.Div(
                                            children=[
                                                dmc.Title("Compare Before & After Feature Scaling", order=4, c=DEEP_NAVY),
                                                dmc.Text("Pick a scaler to transform IPL 2026 Top Run Scorers' Runs and Wickets.", size="xs", c=SECONDARY_TEXT),
                                            ]
                                        ),
                                        dmc.SegmentedControl(
                                            id="datalab-scaler-select",
                                            data=["MinMaxScaler", "StandardScaler", "RobustScaler"],
                                            value="MinMaxScaler",
                                        ),
                                    ],
                                ),
                            ),
                            dmc.Grid(
                                mb="md",
                                children=[
                                    dmc.GridCol(span={"base": 12, "md": 6}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(id="datalab-raw-chart", config={"displayModeBar": False}))),
                                    dmc.GridCol(span={"base": 12, "md": 6}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(id="datalab-norm-chart", config={"displayModeBar": False}))),
                                ],
                            ),
                            dmc.Paper(style=CARD_STYLE, children=html.Div(id="datalab-norm-table")),
                        ],
                    ),
                    # TAB 3: DATA QUALITY & DATA TYPES
                    dmc.TabsPanel(
                        value="quality",
                        children=[
                            dmc.SimpleGrid(
                                cols={"base": 2, "md": 4},
                                spacing="md",
                                mb="md",
                                children=[
                                    stat_card("Valid Matches", f"{qr.get('valid_matches', 0)}", "100% parsed cleanly", "mdi:check-circle", SUCCESS_GREEN),
                                    stat_card("Duplicate Deliveries", f"{qr.get('duplicate_deliveries', 0)}", "Composite key checked", "mdi:content-duplicate", PRIMARY_BLUE),
                                    stat_card("Missing Handled", f"{qr.get('missing_values_handled', 0)}", "Safely filled", "mdi:wrench", ORANGE_CAP),
                                    stat_card("Active Players", f"{summary.get('players_count', 0)}", "IPL 2026 only", "mdi:account-group", SUCCESS_GREEN),
                                ],
                            ),
                            dmc.Paper(
                                style=CARD_STYLE,
                                children=[
                                    dmc.Title("Data Types Found in Our IPL 2026 Dataset", order=4, mb="xs", c=DEEP_NAVY),
                                    dmc.Text("Every column maps directly to Foundation of Data Science Module I & II concepts.", size="xs", c=SECONDARY_TEXT, mb="md"),
                                    _build_table(dtypes_df, max_rows=10),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
            # Handover
            dmc.Paper(
                style=CARD_STYLE,
                children=dmc.Group(
                    justify="space-between",
                    children=[
                        dmc.Text("Handover: Our IPL 2026 data is clean and verified. Let's analyze player performance next!", fw=600, c=PRIMARY_BLUE),
                        dmc.Anchor(href="/player-analytics", underline="never", children=dmc.Button("Go to Member 2 →", color="orange", radius="xl", size="xs")),
                    ],
                ),
            ),
        ]
    )


@callback(
    Output("datalab-match-kpis", "children"),
    Output("datalab-outcome-chart", "figure"),
    Output("datalab-json-preview", "children"),
    Output("datalab-table-preview", "children"),
    Input("datalab-match-select", "value"),
    Input("datalab-filter-select", "value"),
)
def update_match_explorer(match_id: str, filt: str):
    if not match_id:
        return html.Div(), go.Figure(), html.Div(), html.Div()

    deliv = get_match_deliveries(match_id).copy()
    if deliv.empty:
        return html.Div(), go.Figure(), dmc.Text("No deliveries found."), html.Div()

    if filt == "BOUNDARY":
        filtered = deliv[deliv["runs_batter"].isin([4, 6])]
    elif filt == "WICKET":
        filtered = deliv[deliv["is_wicket"] == 1]
    elif filt == "DOT":
        filtered = deliv[deliv["runs_total"] == 0]
    elif filt == "EXTRA":
        filtered = deliv[deliv["runs_extras"] > 0]
    else:
        filtered = deliv

    kpis = dmc.SimpleGrid(
        cols={"base": 2, "md": 4},
        spacing="md",
        mb="md",
        children=[
            stat_card("Balls Shown", f"{len(filtered)}", f"of {len(deliv)} total balls", "mdi:baseball", PRIMARY_BLUE),
            stat_card("Runs in Selection", f"{int(filtered['runs_total'].sum())}", "Batter + Extras", "mdi:scoreboard", ORANGE_CAP),
            stat_card("Boundaries (4s/6s)", f"{int(filtered['runs_batter'].isin([4, 6]).sum())}", "Clean hits", "mdi:fire", SUCCESS_GREEN),
            stat_card("Wickets", f"{int(filtered['is_wicket'].sum())}", "Dismissals", "mdi:close-circle", WICKET_RED),
        ],
    )

    # Outcome distribution chart for the whole match
    def _label(row):
        if row["is_wicket"] == 1:
            return "Wicket"
        if row["runs_extras"] > 0:
            return "Extra"
        if row["runs_batter"] == 6:
            return "Six (6)"
        if row["runs_batter"] == 4:
            return "Four (4)"
        if row["runs_total"] == 0:
            return "Dot (0)"
        return f"{int(row['runs_batter'])} Run(s)"

    counts = deliv.apply(_label, axis=1).value_counts().reset_index()
    counts.columns = ["Outcome", "Balls"]
    fig_out = px.bar(counts, x="Outcome", y="Balls", text="Balls", color="Outcome")
    fig_out.update_layout(showlegend=False)
    apply_sportiq_theme(fig_out, "Ball-by-Ball Outcome Breakdown (Full Match)", height=300)

    # Single JSON delivery card
    sample_row = (filtered if not filtered.empty else deliv).iloc[0]
    raw_sample = {
        "match_id": sample_row["match_id"],
        "innings": int(sample_row["innings_number"]),
        "over": int(sample_row["over_number"]),
        "ball": int(sample_row["ball_number"]),
        "batter": sample_row["batter_name"],
        "bowler": sample_row["bowler_name"],
        "runs": {
            "batter": int(sample_row["runs_batter"]),
            "extras": int(sample_row["runs_extras"]),
            "total": int(sample_row["runs_total"]),
        },
        "is_wicket": bool(sample_row["is_wicket"]),
    }
    json_block = html.Div(
        children=[
            dmc.Title("Raw Cricsheet JSON (1 Ball)", order=5, mb=4, c=DEEP_NAVY),
            dmc.Text("How one delivery arrives before cleaning:", size="xs", c=SECONDARY_TEXT, mb="xs"),
            dmc.Paper(
                p="sm",
                radius="md",
                style={"backgroundColor": DEEP_NAVY, "color": "#E2E8F0", "fontFamily": "monospace", "fontSize": "12px", "overflowX": "auto"},
                children=html.Pre(json.dumps(raw_sample, indent=2), style={"margin": 0}),
            ),
        ]
    )

    display = filtered[["innings_number", "over_number", "ball_number", "batter_name", "bowler_name", "runs_batter", "runs_extras", "runs_total", "is_wicket"]].copy()
    display.columns = ["Inn", "Over", "Ball", "Batter", "Bowler", "Bat Runs", "Extras", "Total", "Wicket"]
    display["Wicket"] = display["Wicket"].map({0: "—", 1: "OUT"})
    table_block = html.Div(
        children=[
            dmc.Title(f"Cleaned Deliveries Table ({filt} — showing first 12 rows)", order=5, mb="xs", c=DEEP_NAVY),
            _build_table(display, max_rows=12),
        ]
    )
    return kpis, fig_out, json_block, table_block


@callback(
    Output("datalab-raw-chart", "figure"),
    Output("datalab-norm-chart", "figure"),
    Output("datalab-norm-table", "children"),
    Input("datalab-scaler-select", "value"),
)
def update_normalization_lab(scaler_name: str):
    pss = get_player_season_stats_df()
    if pss.empty:
        return go.Figure(), go.Figure(), html.Div()

    top = (
        pss.groupby("player_name", as_index=False)[["runs", "wickets"]]
        .sum()
        .sort_values("runs", ascending=False)
        .head(8)
    )
    vals = top[["runs", "wickets"]].values.astype(float)
    if scaler_name == "StandardScaler":
        scaled = StandardScaler().fit_transform(vals)
    elif scaler_name == "RobustScaler":
        scaled = RobustScaler().fit_transform(vals)
    else:
        scaled = MinMaxScaler().fit_transform(vals)

    raw_df = pd.DataFrame(
        {
            "Player": list(top["player_name"]) * 2,
            "Metric": ["Runs"] * len(top) + ["Wickets"] * len(top),
            "Value": np.concatenate([vals[:, 0], vals[:, 1]]),
        }
    )
    fig_raw = px.bar(raw_df, x="Player", y="Value", color="Metric", barmode="group")
    apply_sportiq_theme(fig_raw, "BEFORE Scaling — Wickets Are Invisible Next to Runs!", height=320)

    scaled_df = pd.DataFrame(
        {
            "Player": list(top["player_name"]) * 2,
            "Metric": ["Runs"] * len(top) + ["Wickets"] * len(top),
            "Value": np.round(np.concatenate([scaled[:, 0], scaled[:, 1]]), 3),
        }
    )
    fig_norm = px.bar(scaled_df, x="Player", y="Value", color="Metric", barmode="group")
    apply_sportiq_theme(fig_norm, f"AFTER {scaler_name} — Both Features Are Comparable!", height=320)

    tbl_df = pd.DataFrame(
        {
            "Player": top["player_name"].values,
            "Raw Runs": top["runs"].astype(int).values,
            "Scaled Runs": np.round(scaled[:, 0], 2),
            "Raw Wickets": top["wickets"].astype(int).values,
            "Scaled Wickets": np.round(scaled[:, 1], 2),
        }
    )
    table_block = html.Div(
        children=[
            dmc.Title(f"Exact Values — Raw vs {scaler_name}", order=5, mb="xs", c=DEEP_NAVY),
            _build_table(tbl_df, max_rows=8),
        ]
    )
    return fig_raw, fig_norm, table_block

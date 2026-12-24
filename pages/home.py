"""Homepage for SportIQ — Cricket Performance Intelligence."""
import dash_mantine_components as dmc
import plotly.express as px
import plotly.graph_objects as go
from dash import dcc, html
from dash_iconify import DashIconify

from components.statistics_card import stat_card
from database.repositories import (
    get_dataset_summary,
    get_matches_df,
    get_player_season_stats_df,
)
from theme.colors import DEEP_NAVY, ORANGE_CAP, PRIMARY_BLUE, SECONDARY_TEXT, SUCCESS_GREEN, WHITE
from theme.component_styles import CARD_STYLE, HERO_STYLE
from visualization.chart_theme import apply_sportiq_theme


def _create_pitch_ball_animation() -> go.Figure:
    """Create a stylized animated cricket ball travelling across a pitch."""
    x_frames = [0, 2, 4, 6, 8, 10]
    y_frames = [0.5, 0.45, 0.35, 0.2, 0.4, 0.5]
    frames = [
        go.Frame(
            data=[
                go.Scatter(
                    x=[x_frames[i]],
                    y=[y_frames[i]],
                    mode="markers",
                    marker={"size": 18, "color": "#D9363E", "line": {"color": WHITE, "width": 2}},
                )
            ],
            name=f"f{i}",
        )
        for i in range(len(x_frames))
    ]
    fig = go.Figure(
        data=[
            go.Scatter(
                x=[0],
                y=[0.5],
                mode="markers",
                marker={"size": 18, "color": "#D9363E", "line": {"color": WHITE, "width": 2}},
                name="Cricket Ball",
            )
        ],
        frames=frames,
    )
    fig.add_shape(type="rect", x0=0, y0=0.1, x1=10, y1=0.9, fillcolor="#E6D5B8", line_color="#C4A484", layer="below")
    fig.add_shape(type="line", x0=1, y0=0.1, x1=1, y1=0.9, line={"color": WHITE, "width": 2}, layer="below")
    fig.add_shape(type="line", x0=9, y0=0.1, x1=9, y1=0.9, line={"color": WHITE, "width": 2}, layer="below")
    fig.update_layout(
        height=130,
        margin={"l": 10, "r": 10, "t": 10, "b": 10},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis={"visible": False, "range": [-0.5, 10.5]},
        yaxis={"visible": False, "range": [0, 1]},
        updatemenus=[
            {
                "type": "buttons",
                "showactive": False,
                "x": 0.02,
                "y": 0.95,
                "buttons": [
                    {
                        "label": "▶ Bowl",
                        "method": "animate",
                        "args": [None, {"frame": {"duration": 220, "redraw": True}, "fromcurrent": True}],
                    }
                ],
            }
        ],
    )
    return fig


def layout(selected_season: str = "ALL"):
    summary = get_dataset_summary()
    pss = get_player_season_stats_df()
    matches = get_matches_df()

    if selected_season != "ALL" and not pss.empty:
        pss_view = pss[pss["season_id"] == selected_season]
        matches_view = matches[matches["season_id"] == selected_season]
    else:
        pss_view = pss
        matches_view = matches

    # Top run scorers
    if not pss_view.empty and {"player_id", "player_name", "runs"}.issubset(pss_view.columns):
        top_runs = (
            pss_view.groupby(["player_id", "player_name"], as_index=False)["runs"]
            .sum()
            .sort_values("runs", ascending=False)
            .head(8)
        )
        fig_runs = px.bar(
            top_runs,
            x="runs",
            y="player_name",
            orientation="h",
            text="runs",
            color_discrete_sequence=[ORANGE_CAP],
        )
        fig_runs.update_yaxes(autorange="reversed")
    else:
        fig_runs = go.Figure()
    apply_sportiq_theme(fig_runs, f"Top Run Scorers ({selected_season})", height=320)

    # Top wicket takers
    if not pss_view.empty and {"player_id", "player_name", "wickets"}.issubset(pss_view.columns):
        top_wkts = (
            pss_view.groupby(["player_id", "player_name"], as_index=False)["wickets"]
            .sum()
            .sort_values("wickets", ascending=False)
            .head(8)
        )
        fig_wkts = px.bar(
            top_wkts,
            x="wickets",
            y="player_name",
            orientation="h",
            text="wickets",
            color_discrete_sequence=[PRIMARY_BLUE],
        )
        fig_wkts.update_yaxes(autorange="reversed")
    else:
        fig_wkts = go.Figure()
    apply_sportiq_theme(fig_wkts, f"Top Wicket Takers ({selected_season})", height=320)

    sections = [
        ("01 Player Analytics", "Compare consistency & form", "/player-analytics", "mdi:account-search"),
        ("02 Player DNA", "PCA & K-Means player groups", "/player-dna", "mdi:dna"),
        ("03 Predictions", "Predict runs & win probability", "/prediction-lab", "mdi:crystal-ball"),
        ("04 Team Builder", "Playing XI optimizer & field", "/team-builder", "mdi:account-group"),
        ("05 Match Center", "Replay, What-If & Ethics", "/match-center", "mdi:cricket"),
    ]

    return html.Div(
        children=[
            # Hero Section
            dmc.Paper(
                style=HERO_STYLE,
                mb="lg",
                children=dmc.Grid(
                    align="center",
                    children=[
                        dmc.GridCol(
                            span={"base": 12, "md": 8},
                            children=[
                                dmc.Badge("CRICKET PERFORMANCE INTELLIGENCE", color="orange", variant="filled", mb="sm"),
                                dmc.Title("SPORTIQ", order=1, style={"fontSize": "clamp(2.5rem, 4vw, 3.75rem)", "fontWeight": 800}),
                                dmc.Text("Build teams with data, not assumptions.", size="xl", fw=600, c="#DDE5F3", mb="sm"),
                                dmc.Text(
                                    "Explore real IPL matches, discover player strengths, predict outcomes and build your smartest playing XI.",
                                    size="md",
                                    c="#BCC8E0",
                                    mb="lg",
                                ),
                                dmc.Group(
                                    children=[
                                        dmc.Anchor(
                                            href="/player-analytics",
                                            underline="never",
                                            children=dmc.Button(
                                                "START PRESENTATION",
                                                color="orange",
                                                radius="xl",
                                                size="md",
                                                leftSection=DashIconify(icon="mdi:presentation-play", width=18),
                                            ),
                                        ),
                                        dmc.Anchor(
                                            href="/player-analytics",
                                            underline="never",
                                            children=dmc.Button(
                                                "EXPLORE PLAYERS",
                                                variant="outline",
                                                color="gray",
                                                c=WHITE,
                                                radius="xl",
                                                size="md",
                                            ),
                                        ),
                                    ]
                                ),
                            ],
                        ),
                        dmc.GridCol(
                            span={"base": 12, "md": 4},
                            children=[
                                dcc.Graph(
                                    figure=_create_pitch_ball_animation(),
                                    config={"displayModeBar": False},
                                )
                            ],
                        ),
                    ],
                ),
            ),
            # Dataset Overview KPIs
            dmc.SimpleGrid(
                cols={"base": 2, "sm": 3, "lg": 6},
                spacing="md",
                mb="lg",
                children=[
                    stat_card("Matches", f"{summary.get('matches_count', 0):,}", "Authentic Cricsheet", "mdi:trophy", PRIMARY_BLUE),
                    stat_card("Deliveries", f"{summary.get('deliveries_count', 0):,}", "Ball-by-ball records", "mdi:baseball", ORANGE_CAP),
                    stat_card("Players", f"{summary.get('players_count', 0):,}", "Unique player IDs", "mdi:account-multiple", SUCCESS_GREEN),
                    stat_card("Seasons", f"{summary.get('seasons_count', 0)}", f"{summary.get('earliest_match', '')[:4]}–{summary.get('latest_match', '')[:4]}", "mdi:calendar-range", PRIMARY_BLUE),
                    stat_card("Venues", f"{summary.get('venues_count', 0)}", "Normalized stadiums", "mdi:stadium", ORANGE_CAP),
                    stat_card("Teams", f"{summary.get('teams_count', 0)}", "Franchise histories", "mdi:shield", SUCCESS_GREEN),
                ],
            ),
            # Leaderboards
            dmc.Grid(
                mb="lg",
                children=[
                    dmc.GridCol(span={"base": 12, "md": 6}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(figure=fig_runs, config={"displayModeBar": False}))),
                    dmc.GridCol(span={"base": 12, "md": 6}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(figure=fig_wkts, config={"displayModeBar": False}))),
                ],
            ),
            # Six Interactive Project Sections
            dmc.Title("Six-Member Data Science Storyline", order=3, mb="sm", c=DEEP_NAVY),
            dmc.SimpleGrid(
                cols={"base": 1, "sm": 2, "lg": 3},
                spacing="md",
                children=[
                    dmc.Anchor(
                        href=href,
                        underline="never",
                        children=dmc.Paper(
                            style=CARD_STYLE,
                            children=[
                                dmc.Group(
                                    justify="space-between",
                                    mb=6,
                                    children=[
                                        dmc.Text(title, fw=700, c=PRIMARY_BLUE),
                                        DashIconify(icon=icon, width=22, color=ORANGE_CAP),
                                    ],
                                ),
                                dmc.Text(desc, size="sm", c=SECONDARY_TEXT),
                            ],
                        ),
                    )
                    for title, desc, href, icon in sections
                ],
            ),
        ]
    )

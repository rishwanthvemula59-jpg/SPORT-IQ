"""Member 3 — Player DNA Studio (Modules IV & V: PCA, K-Means, Player Groups)."""
import dash_mantine_components as dmc
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from components.explanation_drawer import explanation_card
from components.statistics_card import stat_card
from config import RANDOM_SEED
from database.repositories import get_player_features_df
from theme.colors import DEEP_NAVY, ORANGE_CAP, PRIMARY_BLUE, SECONDARY_TEXT, SUCCESS_GREEN
from theme.component_styles import CARD_STYLE
from visualization.chart_theme import apply_sportiq_theme


def _name_clusters(df: pd.DataFrame, cluster_col: str, mode: str) -> dict:
    """Assign meaningful cricket labels based on actual cluster centroids."""
    names = {}
    if mode == "bowling":
        means = df.groupby(cluster_col)[["economy", "wickets"]].mean()
        med_econ = means["economy"].median()
        med_wkt = means["wickets"].median()
        for cid, row in means.iterrows():
            if row["wickets"] >= med_wkt and row["economy"] <= med_econ:
                names[cid] = "Strike & Economical"
            elif row["wickets"] >= med_wkt:
                names[cid] = "Wicket-Takers"
            elif row["economy"] <= med_econ:
                names[cid] = "Economical Containers"
            else:
                names[cid] = "Support Bowlers"
    else:
        means = df.groupby(cluster_col)[["batting_avg", "strike_rate"]].mean()
        med_avg = means["batting_avg"].median()
        med_sr = means["strike_rate"].median()
        for cid, row in means.iterrows():
            if row["batting_avg"] >= med_avg and row["strike_rate"] >= med_sr:
                names[cid] = "Elite Match-Winners"
            elif row["strike_rate"] >= med_sr:
                names[cid] = "Explosive Hitters"
            elif row["batting_avg"] >= med_avg:
                names[cid] = "Consistent Anchors"
            else:
                names[cid] = "Support Batters"
    seen = {}
    unique_names = {}
    for cid, label in names.items():
        count = seen.get(label, 0)
        seen[label] = count + 1
        unique_names[cid] = f"{label} ({cid + 1})" if count > 0 else label
    return unique_names


def layout(selected_season: str = "ALL"):
    return html.Div(
        children=[
            dmc.Group(
                justify="space-between",
                mb="md",
                wrap="wrap",
                children=[
                    html.Div(
                        children=[
                            dmc.Badge("MEMBER 3 | MODULES IV & V", color="indigo", variant="light", mb=4),
                            dmc.Title("Player DNA Studio — What Type of Player Is He?", order=2, c=DEEP_NAVY),
                            dmc.Text(
                                "Compress complex stats with PCA and automatically group real IPL players into playing-style archetypes using K-Means.",
                                size="sm",
                                c=SECONDARY_TEXT,
                            ),
                        ]
                    ),
                    dmc.Anchor(
                        href="/prediction-lab",
                        underline="never",
                        children=dmc.Button("Next: Prediction Lab →", color="orange", radius="xl"),
                    ),
                ],
            ),
            explanation_card(
                title="PCA & K-Means Clustering",
                simple_text="PCA turns a big cricket report card (6 stats) into a simple 2-number map. K-Means puts similar players into groups—like sorting apples, oranges, and bananas into baskets!",
                technical_text="PCA projects standardized player features onto orthogonal principal components capturing maximum variance. K-Means partitions players into K clusters minimizing inertia (within-cluster variance). Cluster names are assigned dynamically from real centroid values.",
                formula="PCA: Z = X · W   |   K-Means: min Σ ||x_i - μ_k||²",
                cricket_example="High average + high strike rate players cluster together as 'Elite Match-Winners', while high-SR power hitters form 'Explosive Hitters'.",
            ),
            dmc.Paper(
                style=CARD_STYLE,
                mb="lg",
                children=dmc.Grid(
                    align="end",
                    children=[
                        dmc.GridCol(
                            span={"base": 12, "md": 3},
                            children=dmc.SegmentedControl(
                                id="dna-mode-select",
                                fullWidth=True,
                                data=[
                                    {"value": "batting", "label": "Batting DNA"},
                                    {"value": "bowling", "label": "Bowling DNA"},
                                ],
                                value="batting",
                            ),
                        ),
                        dmc.GridCol(
                            span={"base": 12, "md": 3},
                            children=html.Div(
                                children=[
                                    dmc.Text("Number of Groups (K)", size="xs", fw=600, mb=4),
                                    dmc.Slider(
                                        id="dna-k-slider",
                                        min=2,
                                        max=6,
                                        value=4,
                                        marks=[{"value": i, "label": str(i)} for i in range(2, 7)],
                                    ),
                                ]
                            ),
                        ),
                        dmc.GridCol(
                            span={"base": 12, "md": 3},
                            children=html.Div(
                                children=[
                                    dmc.Text("Minimum Matches Played", size="xs", fw=600, mb=4),
                                    dmc.Slider(
                                        id="dna-min-matches",
                                        min=2,
                                        max=12,
                                        value=5,
                                        marks=[{"value": v, "label": str(v)} for v in [2, 5, 8, 12]],
                                    ),
                                ]
                            ),
                        ),
                        dmc.GridCol(
                            span={"base": 12, "md": 3},
                            children=dmc.Button(
                                "DISCOVER PLAYER GROUPS",
                                id="dna-cluster-btn",
                                color="orange",
                                radius="xl",
                                fullWidth=True,
                            ),
                        ),
                    ],
                ),
            ),
            html.Div(id="dna-kpis"),
            dmc.Grid(
                mb="lg",
                children=[
                    dmc.GridCol(span={"base": 12, "md": 7}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(id="dna-pca-cluster-chart", config={"displayModeBar": False}))),
                    dmc.GridCol(span={"base": 12, "md": 5}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(id="dna-elbow-chart", config={"displayModeBar": False}))),
                ],
            ),
            dmc.Grid(
                mb="lg",
                children=[
                    dmc.GridCol(span={"base": 12, "md": 5}, children=dmc.Paper(style=CARD_STYLE, children=dcc.Graph(id="dna-profile-chart", config={"displayModeBar": False}))),
                    dmc.GridCol(span={"base": 12, "md": 7}, children=dmc.Paper(style=CARD_STYLE, children=html.Div(id="dna-cluster-table"))),
                ],
            ),
            dmc.Paper(
                style=CARD_STYLE,
                children=dmc.Group(
                    justify="space-between",
                    children=[
                        dmc.Text("Handover: We now know what type of player everyone is. Let's predict how they might perform next!", fw=600, c=PRIMARY_BLUE),
                        dmc.Anchor(href="/prediction-lab", underline="never", children=dmc.Button("Go to Member 4 →", color="orange", radius="xl", size="xs")),
                    ],
                ),
            ),
        ]
    )


@callback(
    Output("dna-kpis", "children"),
    Output("dna-pca-cluster-chart", "figure"),
    Output("dna-elbow-chart", "figure"),
    Output("dna-profile-chart", "figure"),
    Output("dna-cluster-table", "children"),
    Input("dna-mode-select", "value"),
    Input("dna-k-slider", "value"),
    Input("dna-min-matches", "value"),
    Input("dna-cluster-btn", "n_clicks"),
)
def update_player_dna(mode: str, k: int, min_matches: int, _n_clicks: int):
    pf = get_player_features_df()
    if pf.empty:
        return html.Div(), go.Figure(), go.Figure(), go.Figure(), html.Div()

    if mode == "bowling":
        feat_cols = ["economy", "bowling_avg", "bowling_sr", "wickets"]
        df = pf[(pf["matches"] >= (min_matches or 5)) & (pf["wickets"] >= 3)].dropna(subset=["economy", "bowling_avg"]).copy()
    else:
        feat_cols = ["batting_avg", "strike_rate", "boundary_pct", "dot_ball_pct", "recent_form", "score_std"]
        df = pf[pf["matches"] >= (min_matches or 5)].dropna(subset=["batting_avg", "strike_rate"]).copy()

    if len(df) < 10:
        empty = go.Figure()
        return dmc.Alert("Lower minimum matches to analyze more players.", color="orange", mb="md"), empty, empty, empty, html.Div()

    X = SimpleImputer(strategy="median").fit_transform(df[feat_cols])
    X_scaled = StandardScaler().fit_transform(X)

    pca = PCA(n_components=2, random_state=RANDOM_SEED)
    coords = pca.fit_transform(X_scaled)
    var_exp = pca.explained_variance_ratio_ * 100

    km = KMeans(n_clusters=k or 4, n_init=10, random_state=RANDOM_SEED)
    raw_labels = km.fit_predict(X_scaled)
    sil = round(float(silhouette_score(X_scaled, raw_labels)), 3)

    df["cluster_id"] = raw_labels
    label_map = _name_clusters(df, "cluster_id", mode)
    df["Archetype"] = df["cluster_id"].map(label_map)
    df["PC1"] = coords[:, 0]
    df["PC2"] = coords[:, 1]

    kpis = dmc.SimpleGrid(
        cols={"base": 2, "md": 4},
        spacing="md",
        mb="lg",
        children=[
            stat_card("Players Analyzed", f"{len(df)}", f"{mode.title()} DNA ({min_matches}+ matches)", "mdi:account-group", PRIMARY_BLUE),
            stat_card("Silhouette Score", f"{sil}", "Higher = cleaner separation", "mdi:chart-bubble", SUCCESS_GREEN),
            stat_card("PCA Variance Kept", f"{var_exp.sum():.1f}%", f"PC1 {var_exp[0]:.1f}% + PC2 {var_exp[1]:.1f}%", "mdi:vector-combine", ORANGE_CAP),
            stat_card("Groups Created", f"{k}", "Auto-named from centroids", "mdi:shape", PRIMARY_BLUE),
        ],
    )

    hover_cols = ["wickets", "economy", "bowling_avg"] if mode == "bowling" else ["runs", "batting_avg", "strike_rate"]
    fig_pca = px.scatter(
        df,
        x="PC1",
        y="PC2",
        color="Archetype",
        hover_name="player_name",
        hover_data=hover_cols,
        size="wickets" if mode == "bowling" else "runs",
        size_max=22,
    )
    apply_sportiq_theme(fig_pca, f"2D PCA Map of {mode.title()} Player Archetypes", height=400)
    fig_pca.update_layout(legend={"y": -0.24}, margin={"b": 96})

    ks = list(range(2, 7))
    inertias = [KMeans(n_clusters=kv, n_init=10, random_state=RANDOM_SEED).fit(X_scaled).inertia_ for kv in ks]
    fig_elbow = px.line(x=ks, y=inertias, markers=True, labels={"x": "Number of Groups (K)", "y": "Inertia (Compactness)"})
    fig_elbow.add_vline(x=k, line_dash="dash", line_color=ORANGE_CAP, annotation_text=f"Selected K={k}")
    apply_sportiq_theme(fig_elbow, "Elbow Method (Pick the Bend)", height=400)

    if mode == "bowling":
        prof = df.groupby("Archetype", as_index=False)[["economy", "wickets"]].mean().round(2)
        fig_prof = px.bar(prof, x="Archetype", y=["economy", "wickets"], barmode="group")
        apply_sportiq_theme(fig_prof, "Average Stats Per Bowler Group", height=360)
    else:
        prof = df.groupby("Archetype", as_index=False)[["batting_avg", "strike_rate"]].mean().round(1)
        fig_prof = px.bar(prof, x="Archetype", y=["batting_avg", "strike_rate"], barmode="group")
        apply_sportiq_theme(fig_prof, "Average Stats Per Batter Group", height=360)
    fig_prof.update_layout(xaxis_tickangle=-15, legend={"y": -0.34}, margin={"b": 110})

    rep_rows = []
    sort_col = "wickets" if mode == "bowling" else "runs"
    for arch, grp in df.groupby("Archetype"):
        top_names = ", ".join(grp.sort_values(sort_col, ascending=False).head(4)["player_name"].tolist())
        rep_rows.append(
            dmc.TableTr(
                [
                    dmc.TableTd(dmc.Badge(arch, color="indigo", variant="light", size="xs")),
                    dmc.TableTd(str(len(grp))),
                    dmc.TableTd(top_names),
                ]
            )
        )
    table = html.Div(
        children=[
            dmc.Title("Who Belongs to Each Group?", order=4, mb="xs", c=DEEP_NAVY),
            dmc.Text("Representative top IPL players inside each discovered cluster.", size="xs", c=SECONDARY_TEXT, mb="sm"),
            html.Div(
                style={"overflowX": "auto"},
                children=dmc.Table(
                    striped=True,
                    highlightOnHover=True,
                    withTableBorder=True,
                    fz="xs",
                    children=[
                        dmc.TableThead(dmc.TableTr([dmc.TableTh("Archetype"), dmc.TableTh("Count"), dmc.TableTh("Example Players")])),
                        dmc.TableTbody(rep_rows),
                    ],
                ),
            ),
        ]
    )

    return kpis, fig_pca, fig_elbow, fig_prof, table

"""Main Dash application entry point for SportIQ."""
import dash
import dash_mantine_components as dmc
from dash import Input, Output, State, _dash_renderer, dcc, html

_dash_renderer._set_react_version("18.2.0")

from components.footer import create_footer
from components.navbar import create_navbar
from config import APP_HOST, APP_PORT
from database.repositories import get_dataset_summary, get_seasons, get_teams, is_data_ready
from pages import (
    home,
    match_center,
    player_analytics,
    player_dna,
    prediction_lab,
    team_builder,
)
from theme.colors import PAGE_BACKGROUND, PRIMARY_TEXT
from theme.typography import FONT_FAMILY

app = dash.Dash(
    __name__,
    suppress_callback_exceptions=True,
    title="SportIQ — Cricket Performance Intelligence",
    update_title="SportIQ | Loading...",
)
server = app.server


def serve_layout():
    seasons = get_seasons() if is_data_ready() else []
    teams = get_teams() if is_data_ready() else []
    summary = get_dataset_summary() if is_data_ready() else {}

    return dmc.MantineProvider(
        theme={
            "fontFamily": FONT_FAMILY,
            "primaryColor": "indigo",
            "defaultRadius": "md",
        },
        children=[
            dcc.Location(id="url", refresh=False),
            dcc.Store(id="presentation-store", data={"active": False, "step": 0}),
            html.Div(
                style={"backgroundColor": PAGE_BACKGROUND, "minHeight": "100vh", "color": PRIMARY_TEXT},
                children=[
                    create_navbar(seasons, teams),
                    dmc.Container(
                        id="page-content",
                        size="1440px",
                        py="lg",
                        children=(
                            home.layout(seasons[0] if seasons else "ALL")
                            if is_data_ready()
                            else dmc.Alert(
                                title="Dataset Not Prepared",
                                color="orange",
                                children="Download ipl_json.zip from https://cricsheet.org/downloads/ipl_json.zip into data/raw/ipl_json.zip, then run `python -m scripts.setup_data` and `python -m scripts.train_models`.",
                            )
                        ),
                    ),
                    create_footer(summary),
                ],
            ),
        ],
    )


app.layout = serve_layout


@app.callback(
    Output("page-content", "children"),
    Input("url", "pathname"),
    Input("global-season-select", "value"),
)
def route_page(pathname: str, selected_season: str):
    if not is_data_ready():
        return dmc.Alert(
            title="Dataset Not Prepared",
            color="orange",
            children="Run `python -m scripts.setup_data` to download and prepare the Cricsheet IPL dataset.",
        )

    season = selected_season or "ALL"
    if pathname == "/player-analytics":
        return player_analytics.layout(season)
    if pathname == "/player-dna":
        return player_dna.layout(season)
    if pathname == "/prediction-lab":
        return prediction_lab.layout(season)
    if pathname == "/team-builder":
        return team_builder.layout(season)
    if pathname == "/match-center":
        return match_center.layout(season)
    return home.layout(season)


@app.callback(
    Output("url", "pathname"),
    Input("start-presentation-btn", "n_clicks"),
    prevent_initial_call=True,
)
def start_presentation(n_clicks):
    if n_clicks:
        return "/player-analytics"
    return dash.no_update


if __name__ == "__main__":
    app.run(host=APP_HOST, port=APP_PORT, debug=False)

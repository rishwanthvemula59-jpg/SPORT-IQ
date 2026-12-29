"""Global navigation bar for SportIQ."""
import dash_mantine_components as dmc
from dash import dcc
from dash_iconify import DashIconify
from theme.colors import DEEP_NAVY, ORANGE_CAP, PRIMARY_BLUE, WHITE

NAV_ITEMS = [
    ("Home", "/", "mdi:home"),
    ("Player Analytics", "/player-analytics", "mdi:account-search"),
    ("Player DNA", "/player-dna", "mdi:dna"),
    ("Predictions", "/prediction-lab", "mdi:crystal-ball"),
    ("Team Builder", "/team-builder", "mdi:account-group"),
    ("Match Center", "/match-center", "mdi:cricket"),
]


def _nav_item(label: str, href: str, icon: str):
    """Render a valid HTML Dash SPA link styled as a navbar button."""
    return dcc.Link(
        href=href,
        className="sportiq-nav-link",
        style={
            "textDecoration": "none",
            "color": WHITE,
            "padding": "6px 10px",
            "borderRadius": "8px",
            "fontSize": "12px",
            "fontWeight": 600,
            "display": "inline-flex",
            "alignItems": "center",
            "gap": "6px",
            "transition": "background-color 150ms ease",
        },
        children=[
            DashIconify(icon=icon, width=15, color=WHITE),
            label,
        ],
    )


def create_navbar(seasons: list, teams: list):
    """Create the top IPL-inspired horizontal navigation bar."""
    return dmc.Paper(
        shadow="sm",
        p="sm",
        style={
            "background": f"linear-gradient(90deg, {DEEP_NAVY} 0%, {PRIMARY_BLUE} 100%)",
            "color": WHITE,
            "borderRadius": 0,
            "position": "sticky",
            "top": 0,
            "zIndex": 100,
        },
        children=dmc.Container(
            size="1440px",
            children=dmc.Group(
                justify="space-between",
                wrap="wrap",
                gap="sm",
                children=[
                    dcc.Link(
                        href="/",
                        style={"textDecoration": "none"},
                        children=dmc.Group(
                            gap="xs",
                            children=[
                                DashIconify(icon="mdi:cricket", width=28, color=ORANGE_CAP),
                                dmc.Text("SportIQ", fw=800, size="xl", c=WHITE),
                                dmc.Badge("DATA SCIENCE", color="orange", variant="filled", size="xs"),
                            ],
                        ),
                    ),
                    dmc.Group(
                        gap="xs",
                        wrap="wrap",
                        children=[_nav_item(label, href, icon) for label, href, icon in NAV_ITEMS],
                    ),
                    dmc.Group(
                        gap="xs",
                        children=[
                            dmc.Select(
                                id="global-season-select",
                                data=[{"value": "ALL", "label": "All Seasons"}]
                                + [{"value": s, "label": f"Season {s}"} for s in seasons],
                                value=seasons[0] if seasons else "ALL",
                                size="xs",
                                w=135,
                                allowDeselect=False,
                            ),
                            dmc.Switch(
                                id="presentation-mode-switch",
                                label="Present",
                                size="xs",
                                color="orange",
                                styles={"label": {"color": WHITE, "fontSize": "12px"}},
                            ),
                            dmc.Button(
                                "START PRESENTATION",
                                id="start-presentation-btn",
                                color="orange",
                                radius="xl",
                                size="xs",
                                leftSection=DashIconify(icon="mdi:presentation-play", width=16),
                            ),
                        ],
                    ),
                ],
            ),
        ),
    )

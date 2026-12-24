"""Reusable KPI and statistics card components."""
import dash_mantine_components as dmc
from dash_iconify import DashIconify
from theme.colors import PRIMARY_BLUE, SECONDARY_TEXT
from theme.component_styles import CARD_STYLE
from theme.typography import TABULAR_NUMS_STYLE


def stat_card(title: str, value: str, subtitle: str = "", icon: str = "mdi:chart-bar", accent: str = PRIMARY_BLUE):
    """Render a clean white IPL-style KPI card."""
    return dmc.Paper(
        style={**CARD_STYLE, "borderTop": f"3px solid {accent}"},
        children=[
            dmc.Group(
                justify="space-between",
                mb=6,
                children=[
                    dmc.Text(title, size="xs", fw=600, c=SECONDARY_TEXT),
                    DashIconify(icon=icon, width=20, color=accent),
                ],
            ),
            dmc.Text(value, size="xl", fw=800, style=TABULAR_NUMS_STYLE),
            dmc.Text(subtitle, size="xs", c=SECONDARY_TEXT, mt=4) if subtitle else None,
        ],
    )

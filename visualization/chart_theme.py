"""Consistent Plotly chart theme for SportIQ."""
import plotly.graph_objects as go
from theme.colors import (
    BORDER_COLOR,
    DEEP_NAVY,
    ORANGE_CAP,
    PRIMARY_BLUE,
    SECONDARY_TEXT,
    SUCCESS_GREEN,
    WHITE,
    WICKET_RED,
)
from theme.typography import FONT_FAMILY

SPORTIQ_COLORWAY = [
    PRIMARY_BLUE,
    ORANGE_CAP,
    SUCCESS_GREEN,
    WICKET_RED,
    "#3B82F6",
    "#8B5CF6",
    "#14B8A6",
]


def apply_sportiq_theme(fig: go.Figure, title: str = "", height: int = 380) -> go.Figure:
    """Apply consistent IPLT20-inspired styling to any Plotly figure."""
    fig.update_layout(
        title={
            "text": title,
            "font": {"size": 15, "color": DEEP_NAVY, "family": FONT_FAMILY},
            "x": 0.02,
            "xanchor": "left",
            "y": 0.96,
            "yanchor": "top",
        }
        if title
        else None,
        font={"family": FONT_FAMILY, "color": DEEP_NAVY, "size": 13},
        paper_bgcolor=WHITE,
        plot_bgcolor="#F8FAFF",
        colorway=SPORTIQ_COLORWAY,
        height=height,
        margin={"l": 52, "r": 24, "t": 56 if title else 24, "b": 82},
        xaxis={
            "gridcolor": BORDER_COLOR,
            "linecolor": BORDER_COLOR,
            "tickfont": {"color": SECONDARY_TEXT},
            "automargin": True,
        },
        yaxis={
            "gridcolor": BORDER_COLOR,
            "linecolor": BORDER_COLOR,
            "tickfont": {"color": SECONDARY_TEXT},
            "automargin": True,
        },
        legend={
            "orientation": "h",
            "yanchor": "top",
            "y": -0.22,
            "xanchor": "center",
            "x": 0.5,
            "title": {"text": ""},
        },
        hovermode="closest",
    )
    return fig

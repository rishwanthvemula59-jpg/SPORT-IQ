"""Reusable component style dictionaries for SportIQ."""
from theme.colors import BORDER_COLOR, DEEP_NAVY, PRIMARY_BLUE, WHITE
from theme.spacing import CARD_RADIUS

CARD_STYLE = {
    "backgroundColor": WHITE,
    "border": f"1px solid {BORDER_COLOR}",
    "borderRadius": CARD_RADIUS,
    "boxShadow": "0 4px 16px rgba(6, 22, 69, 0.05)",
    "padding": "20px",
}

HERO_STYLE = {
    "background": f"linear-gradient(135deg, {DEEP_NAVY} 0%, {PRIMARY_BLUE} 100%)",
    "borderRadius": "16px",
    "color": WHITE,
    "padding": "36px 32px",
    "boxShadow": "0 12px 32px rgba(6, 22, 69, 0.18)",
}

SCOREBOARD_STYLE = {
    "background": f"linear-gradient(180deg, {DEEP_NAVY} 0%, #0D245C 100%)",
    "borderRadius": CARD_RADIUS,
    "color": WHITE,
    "padding": "24px",
    "border": "1px solid rgba(255,255,255,0.12)",
}

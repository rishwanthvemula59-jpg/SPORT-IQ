"""Footer component for SportIQ."""
import dash_mantine_components as dmc
from theme.colors import BORDER_COLOR, SECONDARY_TEXT, WHITE


def create_footer(dataset_summary: dict):
    """Render dataset credits and academic footer."""
    matches = dataset_summary.get("matches_count", 0)
    deliveries = dataset_summary.get("deliveries_count", 0)
    seasons = dataset_summary.get("seasons_count", 0)
    return dmc.Paper(
        mt="xl",
        p="lg",
        style={"backgroundColor": WHITE, "borderTop": f"1px solid {BORDER_COLOR}"},
        children=dmc.Container(
            size="1440px",
            children=dmc.Group(
                justify="space-between",
                wrap="wrap",
                children=[
                    dmc.Text(
                        "SportIQ — Second-Year B.Tech CSE Foundation of Data Science Flagship Project. "
                        "Original product identity; not affiliated with IPL or BCCI.",
                        size="xs",
                        c=SECONDARY_TEXT,
                    ),
                    dmc.Text(
                        f"Data Source: Cricsheet IPL JSON | {matches:,} Matches | {deliveries:,} Deliveries | {seasons} Seasons",
                        size="xs",
                        fw=600,
                        c=SECONDARY_TEXT,
                    ),
                ],
            ),
        ),
    )

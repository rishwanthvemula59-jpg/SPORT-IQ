"""Explain Simply (ELI6) and Technical Explanation component."""
import dash_mantine_components as dmc
from dash_iconify import DashIconify
from theme.colors import ORANGE_CAP, PRIMARY_BLUE, SECONDARY_TEXT


def explanation_card(
    title: str,
    simple_text: str,
    formula: str = "",
    technical_text: str = "",
    cricket_example: str = "",
):
    """Render an Explain Simply + expandable Technical Explanation block."""
    return dmc.Paper(
        withBorder=True,
        radius="md",
        p="md",
        mb="md",
        style={"backgroundColor": "#F8FAFF", "borderLeft": f"4px solid {ORANGE_CAP}"},
        children=[
            dmc.Group(
                gap="xs",
                mb=6,
                children=[
                    DashIconify(icon="mdi:lightbulb-on-outline", width=20, color=ORANGE_CAP),
                    dmc.Text(f"Explain Simply: {title}", fw=700, size="sm", c=PRIMARY_BLUE),
                ],
            ),
            dmc.Text(simple_text, size="sm", mb=8),
            dmc.Accordion(
                variant="contained",
                radius="sm",
                children=[
                    dmc.AccordionItem(
                        value="tech",
                        children=[
                            dmc.AccordionControl(
                                dmc.Text("Technical Explanation & Formula", size="xs", fw=600, c=SECONDARY_TEXT)
                            ),
                            dmc.AccordionPanel(
                                children=[
                                    dmc.Text(technical_text, size="xs", mb=6) if technical_text else None,
                                    dmc.Code(formula, block=True, mb=6) if formula else None,
                                    dmc.Text(f"Cricket Example: {cricket_example}", size="xs", c=SECONDARY_TEXT)
                                    if cricket_example
                                    else None,
                                ]
                            ),
                        ],
                    )
                ],
            ),
        ],
    )

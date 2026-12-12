"""Nearby competitors and the gap the business could fill."""

NAME = "competitors"
TITLE = "Competitors"
BUTTON = "Check the market"
EXTRA_LABEL = None


def build_question(business, area, extra):
    return f"I run a {business} in {area}. Who competes with me nearby, and where is the gap?"

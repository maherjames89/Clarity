"""Upcoming local events where the business could sell or promote."""

NAME = "events"
TITLE = "Events"
BUTTON = "Find events"
EXTRA_LABEL = None


def build_question(business, area, extra):
    return f"I run a {business} in {area}. Which upcoming local fairs, markets and events could I join?"

"""A ready-to-edit message to an event organizer or a customer."""

NAME = "outreach"
TITLE = "Outreach"
BUTTON = "Draft message"
EXTRA_LABEL = "Who are you writing to, and why? (for example, paste an event from the Events tab)"


def build_question(business, area, extra):
    goal = extra.strip() or "an organizer of a nearby market, asking for a stall"
    return f"I run a {business} in {area}. Draft a message for this: {goal}"

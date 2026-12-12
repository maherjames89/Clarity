"""A ready-to-edit message to an event organizer or a customer."""

NAME = "outreach"
TITLE = "Outreach"
BUTTON = "Draft message"
EXTRA_LABEL = "Who are you writing to, and why? (for example, paste an event from the Events tab)"

DEFAULT_GOAL = "the organizer of a nearby farmers market or street fair, asking for a vendor stall"


def build_question(business, area, extra):
    goal = (extra or "").strip() or DEFAULT_GOAL
    return (
        f"I run a {business} in {area}. Draft a message for this: {goal}\n"
        "Use only facts I gave you or facts a source states; put everything else in [brackets]."
    )

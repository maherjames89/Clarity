"""Upcoming local events where the business could sell or promote."""
from pydantic import BaseModel, Field

NAME = "events"
TITLE = "Events"
BUTTON = "Find events"
EXTRA_LABEL = None


class Event(BaseModel):
    name: str
    date: str = Field(description='As the source gives it, or "not found"')
    place: str
    how_to_apply: str
    deadline: str
    fee: str
    url: str = Field(description="The source page")


class Report(BaseModel):
    events: list[Event] = Field(description="Up to 5 upcoming events, soonest first")
    top_pick: str = Field(description="The one event to act on first, and why, in one or two sentences")


def build_question(business, area, extra):
    return f"I run a {business} in {area}. Which upcoming local fairs, markets and events could I join?"

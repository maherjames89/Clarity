"""A ready-to-edit message to an event organizer or a customer."""
from pydantic import BaseModel, Field

NAME = "outreach"
TITLE = "Outreach"
BUTTON = "Draft message"
EXTRA_LABEL = "Who are you writing to, and why? (or pick an event on the Events tab)"


class Report(BaseModel):
    send_to: str = Field(description='Email address or contact page from the sources, or "not found"')
    subject: str
    message: str = Field(description="Under 120 words, with [brackets] for details only the owner knows")
    tips: list[str] = Field(description="Up to 3 things to check or know before sending")
    sources: list[str] = Field(description="URLs used")


def build_question(business, area, extra):
    goal = extra.strip() or "an organizer of a nearby market, asking for a stall"
    return f"I run a {business} in {area}. Draft a message for this: {goal}"

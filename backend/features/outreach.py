"""First touch: the owner's resident SDR drafts a short first email to an event organizer."""
from pydantic import BaseModel, Field

NAME = "outreach"
TITLE = "Outreach"
BUTTON = "Draft first email"
EXTRA_LABEL = "Which event or contact? (pick one on the Events tab, or leave blank for a nearby market)"


class Report(BaseModel):
    send_to: str = Field(description='Email address or contact page from the sources, or "not found"')
    subject: str = Field(description="Under 8 words, names the event and the ask")
    message: str = Field(
        description="First email, 50 to 90 words: one sourced event detail, one ask, "
        "[brackets] for details only the owner knows"
    )
    tips: list[str] = Field(description="Up to 3 things to check or know before sending")
    sources: list[str] = Field(description="URLs used")

DEFAULT_GOAL = "the organizer of a nearby farmers market or street fair, asking for a vendor stall"


def build_question(business, area, extra):
    goal = (extra or "").strip() or DEFAULT_GOAL
    return (
        f"I run a {business} in {area}. Draft a first-touch email for this: {goal}\n"
        "Use only facts I gave you or facts a source states; put everything else in [brackets]."
    )

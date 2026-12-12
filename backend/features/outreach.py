"""First touch: the owner's resident SDR drafts a short first email to an event organizer."""
from pydantic import BaseModel, Field

NAME = "outreach"
TITLE = "Outreach"
BUTTON = "Draft first email"
EXTRA_LABEL = "Which event or contact? (pick one on the Events tab, or leave blank for a nearby market)"
DEFAULT_GOAL = "the organizer of a nearby farmers market or street fair, asking for a vendor stall"
MAX_MARKET_ITEMS = 2  # keep the request short; one angle is enough


class Report(BaseModel):
    send_to: str = Field(description='Application form, email or contact page from the sources, or "not found"')
    subject: str = Field(description="Under 8 words, names the event and the ask")
    message: str = Field(
        description="First email, 50 to 100 words: one sourced event detail, what the business adds, "
        "one ask, [brackets] for details only the owner knows"
    )
    follow_up_dm: str = Field(
        default="not needed", description='One or two sentences for Instagram or text, or "not needed"'
    )
    tips: list[str] = Field(
        description="Up to 4: conflicting or unconfirmed details first, then fees, refunds, "
        "equipment and permits to check before paying"
    )
    sources: list[str] = Field(description="URLs used")


def _found(text):
    return bool(text) and text.strip().lower() != "not found"


def market_context(report):
    """Summarize Market tab results for the outreach request; "" when there are none."""
    if not report:
        return ""
    gaps = [g["gap"] for g in report.get("gaps", []) if _found(g.get("gap"))]
    complaints = [c["complaints"] for c in report.get("competitors", []) if _found(c.get("complaints"))]
    parts = []
    if gaps:
        parts.append("gaps I could fill: " + "; ".join(gaps[:MAX_MARKET_ITEMS]))
    if complaints:
        parts.append("what nearby customers complain about: " + "; ".join(complaints[:MAX_MARKET_ITEMS]))
    return f"Market research from my Market tab (based on web sources): {'. '.join(parts)}." if parts else ""


def build_question(business, area, extra):
    goal = (extra or "").strip() or DEFAULT_GOAL
    return (
        f"I run a {business} in {area}. Draft a first-touch email for this: {goal}\n"
        "Use only facts I gave you or facts a source states; put everything else in [brackets]."
    )

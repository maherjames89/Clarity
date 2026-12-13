"""First touch: the owner's resident SDR drafts a short first email to an event organizer."""
from typing import Literal

from pydantic import BaseModel, Field

from . import base
from .base import Job

INPUT_LABEL = "Which event or contact? (pick one on the Events tab, or leave blank for a nearby market)"
DEFAULT_GOAL = "the organizer of a nearby farmers market or street fair, asking for a vendor stall"
MAX_MARKET_ITEMS = 2  # keep the request short; one angle is enough


class Tip(BaseModel):
    kind: Literal["conflict", "missing", "stall", "check"] = Field(
        description='"conflict": sources disagree; "missing": couldn\'t confirm; "stall": something for the stall '
        'or to ask in person, such as the sign-up line; "check": money, equipment or permits to check before paying'
    )
    text: str = Field(description="One sentence of at most 30 words")
    url: str = Field(default="", description='The page behind this tip, or ""')


class Report(base.Report):
    send_to: str = Field(description='Application form, email or contact page from the sources, or "not found"')
    send_to_url: str = Field(default="", description='The page that shows send_to, or ""')
    angle: str = Field(default="", description="Why this pitch fits this event, in one sentence. A judgment, not a fact")
    subject: str = Field(description="Under 8 words, names the event and the ask")
    message: str = Field(
        description="First email, 50 to 100 words: one sourced event detail, what the business adds, "
        "one ask, [brackets] for details only the owner knows"
    )
    follow_up_dm: str = Field(
        default="not needed", description='One or two sentences for Instagram or text, or "not needed"'
    )
    tip_items: list[Tip] = Field(
        default_factory=list,
        description="Up to 4: conflicting or unconfirmed details first, then fees, refunds, equipment and permits "
        "to check before paying",
    )
    tips: list[str] = Field(default_factory=list, description="Leave empty: filled from tip_items")
    sources: list[str] = Field(description="URLs used")


def _found(text):
    return bool(text) and text.strip().lower() != "not found"


def market_context(earlier):
    """Gaps and complaints from an earlier Competitors run, for the email's angle; "" when there is none."""
    report = earlier.get("competitors")
    if not report:
        return ""
    gaps = [g["gap"] for g in report.get("gaps", []) if _found(g.get("gap"))]
    complaints = [c["complaints"] for c in report.get("competitors", []) if _found(c.get("complaints"))]
    parts = []
    if gaps:
        parts.append("gaps I could fill: " + "; ".join(gaps[:MAX_MARKET_ITEMS]))
    if complaints:
        parts.append("what nearby customers complain about: " + "; ".join(complaints[:MAX_MARKET_ITEMS]))
    return f"Market research from my Competitors check (based on web sources): {'. '.join(parts)}." if parts else ""


def build_question(business, extra):
    goal = (extra or "").strip() or DEFAULT_GOAL
    return (
        f"I run a {business.name} in {business.area}. Draft a first-touch email for this: {goal}\n"
        "Use only facts I gave you or facts a source states; put everything else in [brackets]."
    )


def finish(report, run):
    """tips (plain text, for older screens) and tip_items (typed) always say the same thing."""
    if report["tip_items"]:
        report["tips"] = [tip["text"] for tip in report["tip_items"]]
    else:
        report["tip_items"] = [{"kind": "check", "text": text, "url": ""} for text in report["tips"]]
    return report


JOB = Job(
    name="outreach",
    title="Outreach",
    button="Draft first email",
    question=build_question,
    report=Report,
    tools=("web_search", "organizer_posts", "read_page"),
    input_label=INPUT_LABEL,
    uses=market_context,
    finish=finish,
)

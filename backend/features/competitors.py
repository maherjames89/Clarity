"""Nearby competitors and the gap the business could fill."""
from pydantic import BaseModel, Field

NAME = "competitors"
TITLE = "Competitors"
BUTTON = "Check the market"
EXTRA_LABEL = None


class Competitor(BaseModel):
    name: str
    sells: str
    price: str = Field(description='Typical price, or "not found"')
    praise: str
    complaints: str
    url: str = Field(description="The source page")


class Gap(BaseModel):
    gap: str = Field(description="Something the owner could offer that competitors don't")
    evidence: str = Field(description="What in the sources shows this gap")
    url: str = Field(description="The source page")


class Report(BaseModel):
    summary: str = Field(description="The market in one or two sentences")
    competitors: list[Competitor] = Field(description="Up to 5 nearby competitors")
    gaps: list[Gap] = Field(description="Up to 3 gaps")
    next_step: str = Field(description="One thing to do this week")


def build_question(business, area, extra):
    return f"I run a {business} in {area}. Who competes with me nearby, and where is the gap?"

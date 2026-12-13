"""Is the idea worth pursuing here? Demand, competition, costs, rules and price, each rated from sources."""
from typing import Literal

from pydantic import BaseModel, Field

from . import base
from .base import Job


class Factor(BaseModel):
    factor: Literal["Demand", "Competition", "Startup costs", "Rules and permits", "Pricing"]
    rating: int = Field(ge=1, le=5, description="1 = works against the idea, 5 = strongly in its favor")
    finding: str = Field(description="What the sources show, in one or two sentences")
    url: str = Field(description='The main source page, or "not found"')


class Cost(BaseModel):
    item: str = Field(description="For example a permit, a kitchen rental or a market stall fee")
    estimate: str = Field(description='As the source gives it, or "not found"')
    url: str
    frequency: str = Field(default="not found", description='How often it is paid, as the source says: "one-time", "monthly", "yearly", "per event"; or "not found"')


class PricePoint(BaseModel):
    seller: str = Field(description="A nearby business selling something similar")
    price: float = Field(description="Price per unit in dollars, as the source gives it")
    url: str


class Report(base.Report):
    verdict: Literal["Promising", "Possible with changes", "Risky"]
    headline: str = Field(description='The answer in at most 12 plain words, without repeating the verdict, e.g. "Yes, if you start at smaller markets first"')
    verdict_reason: str = Field(description="Why, in two sentences, citing the strongest evidence")
    factors: list[Factor] = Field(description="One for each of the five factors")
    your_price: float | None = Field(description="The owner's price per unit in dollars, only if they gave one")
    price_unit: str = Field(description='What one unit is, e.g. "per cupcake"')
    local_prices: list[PricePoint] = Field(description="Up to 6 nearby prices for the same unit, from sources only")
    costs: list[Cost] = Field(description="Up to 6 startup costs found")
    risks: list[str] = Field(description="Up to 3 biggest risks")
    risk_urls: list[str] = Field(default_factory=list, description='The source page for each risk, in the same order; "" when a risk has no source')
    next_steps: list[str] = Field(description="Up to 3 cheap ways to test the idea before spending big")
    unknowns: list[str] = Field(description="Questions the sources couldn't answer")


def build_question(business, extra):
    question = f"Is this a feasible business to start in {business.area}: {business.name}?"
    if (extra or "").strip():
        question += f"\n\nWhat I most want to know, in my own words: {extra.strip()}"
    return question


JOB = Job(
    name="feasibility",
    title="Test an idea",
    button="Check my idea",
    question=build_question,
    report=Report,
    tools=("web_search", "deep_research", "local_sentiment"),
    input_label="What do you most want to know? (optional, e.g. could I start at farmers markets?)",
)

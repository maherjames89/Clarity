"""What a job is. A job file fills in a Job; the engine does the rest."""
import json
from dataclasses import dataclass, field
from typing import Callable, Literal

from pydantic import BaseModel, model_validator


class Report(BaseModel):
    """Base for every job's report."""

    @model_validator(mode="before")
    @classmethod
    def _unpack(cls, data):
        """Claude sometimes sends a nested part as JSON text. Unpack it rather than fail and resend everything."""
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, str) and value.strip()[:1] in ("{", "["):
                    try:
                        data[key] = json.loads(value)
                    except ValueError:
                        pass
        return data


@dataclass
class Business:
    """The owner's profile, shared by every job."""

    name: str  # "Ballard Cupcake Co., a cupcake shop", or the idea
    area: str  # "Ballard, Seattle"
    details: str = ""  # in their own words: what they sell, prices, goals
    stage: Literal["running", "idea"] = "running"
    link: str = ""  # their website or Google Maps link

    def context(self):
        """What every job's question ends with."""
        if self.stage == "idea":
            text = 'This is an idea: the business is not open yet, so read "I run" as "I plan to run".'
        else:
            text = "I already run this business; it is open now."
            if self.link.strip():
                text += f" Our link: {self.link.strip()} (search it to learn what we sell and charge)."
        if self.details.strip():
            text += f"\n\nMore about my business or idea, in my own words: {self.details.strip()}"
        return text


@dataclass
class Option:
    """A switch the owner can turn on for a job. It adds tools and tells Claude how to use them."""

    label: str
    default: bool
    help: str
    tools: tuple = ()
    hint: str = ""


def keep(report, run):
    return report


@dataclass
class Job:
    name: str
    title: str
    button: str
    question: Callable  # question(business, extra) -> the request to Claude
    report: type[BaseModel]
    tools: tuple = ("web_search",)
    input_label: str | None = None  # an optional text box for the owner
    options: dict = field(default_factory=dict)  # key -> Option
    max_rounds: int | None = None
    uses: Callable | None = None  # uses(earlier results by job name) -> more context for the question
    finish: Callable = keep  # finish(report, run) -> report, after the shared checks; run is a RunInfo
    prompt: str = ""  # file name in prompts/; defaults to name

    def describe(self):
        """The job as plain data, for a screen to draw its form."""
        return {
            "name": self.name, "title": self.title, "button": self.button, "input_label": self.input_label,
            "options": [{"key": k, "label": o.label, "default": o.default, "help": o.help} for k, o in self.options.items()],
        }


@dataclass
class RunInfo:
    """What a job's finish() may need besides the report."""

    business: Business
    options: dict
    searches: list

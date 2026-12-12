"""One results component per feature, one owner per file. Each has render(data)."""
from . import competitors, events, feasibility, outreach

RENDERERS = {
    "feasibility": feasibility.render, "events": events.render,
    "competitors": competitors.render, "outreach": outreach.render,
}

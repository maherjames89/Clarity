"""One results component per feature, one owner per file. Each has render(data)."""
from . import competitors, events, outreach

RENDERERS = {"events": events.render, "competitors": competitors.render, "outreach": outreach.render}

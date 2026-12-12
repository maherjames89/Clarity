"""One file per feature, one owner per file.

A feature file has NAME, TITLE, BUTTON, EXTRA_LABEL (a text box, or None) and
build_question(business, area, extra). Its instructions for Claude are in prompts/<NAME>.txt.
"""
from .. import config
from . import competitors, events, outreach

FEATURES = [events, competitors, outreach]


def instructions_for(name):
    return (config.ROOT / "prompts" / f"{name}.txt").read_text()

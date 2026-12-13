"""Settings. Everything you would normally tune is here; the instructions for Claude are in prompts/."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).parent.parent
load_dotenv(ROOT / ".env", override=True)

# Screen
APP_TITLE = "Clarity"
TAGLINE = "Clear, sourced answers for your local business, from first idea to busy season."

# Model
MODEL = "claude-haiku-5-5"
MAX_TOKENS = 16000  # longest reply
MAX_TOOL_ROUNDS = 5  # rounds of tool calls before the report is due; a job can lower it
JUDGE_MODEL = "claude-sonnet-5-5"  # grades eval answers; keep it different from MODEL
PROVIDERS = {"Anthropic": "ANTHROPIC_API_KEY", "OpenRouter": "OPENROUTER_API_KEY"}

# Tavily
SEARCH_DEPTH = "basic"  # "advanced" costs more credits
SEARCH_MAX_RESULTS = 5
SNIPPET_CHARS = 300  # how much of each search result Claude reads
PAGE_CHARS = 2500  # how much of each page Claude reads from Extract or Crawl
SENTIMENT_SITES = ["reddit.com", "nextdoor.com", "yelp.com", "x.com", "tiktok.com", "instagram.com", "facebook.com"]
SENTIMENT_DAYS = 730  # what locals say: only posts from the last two years count as today's demand
SOCIAL_SITES = ["instagram.com", "facebook.com", "x.com", "threads.com", "linkedin.com"]
SOCIAL_DAYS = 90  # an organizer's posts: only recent ones say what this season needs
RESEARCH_MODEL = "mini"  # Tavily Research: "mini" is faster, "pro" goes deeper
RESEARCH_TIMEOUT = 300  # seconds before giving up on a research task
REPORT_CHARS = 8000  # how much of a research report Claude reads

# How long a saved Tavily answer is reused, in hours. Events and prices change, so searches expire soonest.
CACHE_HOURS = {"search": 24, "sentiment": 72, "social": 24, "extract": 72, "map": 72, "crawl": 72, "research": 168, "images": 168}

PROMPTS = ROOT / "prompts"
SYSTEM_PROMPT = PROMPTS / "system.txt"  # shared by every run; evals may swap it
CACHE_DIR = ROOT / ".cache"
WATCH_FILE = ROOT / "market_watch.json"


def available_providers():
    return [name for name, var in PROVIDERS.items() if os.environ.get(var)]


def prompt(name):
    """The instructions in prompts/<name>.txt."""
    return (PROMPTS / f"{name}.txt").read_text()

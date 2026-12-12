"""Settings. Everything you would normally customize is here or in prompt.txt."""
import os
from pathlib import Path

from dotenv import load_dotenv

# Screen
APP_TITLE = "Clarity"
TAGLINE = "Clear, sourced answers for your local business, from first idea to busy season."
INPUT_HINT = "Ask anything about your business"
SHOW_ASK_ANYTHING = False  # the free-form chat tab; hidden for now

# Model
MODEL = "claude-haiku-5-5"
MAX_TOKENS = 16000  # longest reply
MAX_TOOL_ROUNDS = 5
JUDGE_MODEL = "claude-sonnet-5-5"  # grades eval answers; keep it different from MODEL

# Search
SEARCH_MAX_RESULTS = 5
SEARCH_DEPTH = "basic"  # "advanced" costs more Tavily credits
SNIPPET_CHARS = 300  # how much of each result Claude reads
RESEARCH_MODEL = "mini"  # Tavily Research: "mini" is faster, "pro" goes deeper
RESEARCH_TIMEOUT = 240  # seconds before giving up on a research task
SENTIMENT_SITES = ["reddit.com", "nextdoor.com", "yelp.com", "x.com", "tiktok.com", "instagram.com", "facebook.com"]

ROOT = Path(__file__).parent.parent
PROMPT_FILE = ROOT / "prompt.txt"
CACHE_FILE = ROOT / "tavily_cache.json"
PROVIDERS = {"Anthropic": "ANTHROPIC_API_KEY", "OpenRouter": "OPENROUTER_API_KEY"}

load_dotenv(ROOT / ".env", override=True)


def available_providers():
    return [name for name, var in PROVIDERS.items() if os.environ.get(var)]

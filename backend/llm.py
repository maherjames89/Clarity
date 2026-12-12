"""Claude client for each provider. Same SDK for both; only the URL, key and model ID change."""
import os
import re

import anthropic

from . import config


def make_client(provider):
    base_url = "https://api.anthropic.com" if provider == "Anthropic" else "https://openrouter.ai/api"
    return anthropic.Anthropic(api_key=os.environ[config.PROVIDERS[provider]], base_url=base_url)


def model_id(provider, model=None):
    model = model or config.MODEL
    if provider == "Anthropic":
        return model
    # OpenRouter writes versions with a dot: claude-opus-5-5 -> anthropic/claude-opus-5.5
    return "anthropic/" + re.sub(r"-(\d+)-(\d+)$", r"-\1.\2", model)

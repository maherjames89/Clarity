"""Claude client for each provider. Same SDK for both; only the URL, key and model ID change."""
import os
import re

import anthropic

from . import config

_clients = {}


def client(provider):
    if provider not in _clients:
        base_url = "https://api.anthropic.com" if provider == "Anthropic" else "https://openrouter.ai/api"
        _clients[provider] = anthropic.Anthropic(api_key=os.environ[config.PROVIDERS[provider]], base_url=base_url)
    return _clients[provider]


def model_id(provider, model=None):
    model = model or config.MODEL
    if provider == "Anthropic":
        return model
    # OpenRouter writes versions with a dot: claude-opus-5-5 -> anthropic/claude-opus-5.5
    return "anthropic/" + re.sub(r"-(\d+)-(\d+)$", r"-\1.\2", model)


def default_provider():
    available = config.available_providers()
    if not available:
        raise RuntimeError("Add ANTHROPIC_API_KEY or OPENROUTER_API_KEY to .env")
    return available[0]

"""Web front end for Main Street Helper: serves web/static and streams agent progress.

Run from the repo root:  python -m web.server   then open http://localhost:8000
Uses only the standard library on top of the existing backend, so requirements.txt is unchanged.
"""
import json
import logging
import os
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import anthropic

from backend import config
from backend.agent import run_agent
from backend.features import FEATURES, instructions_for

STATIC_DIR = Path(__file__).parent / "static"
PORT = int(os.environ.get("PORT", "8000"))
MAX_BODY_BYTES = 64 * 1024
MAX_FIELD_CHARS = 2000
MAX_HISTORY_TURNS = 20
FEATURES_BY_NAME = {feature.NAME: feature for feature in FEATURES}

log = logging.getLogger("web")


def _text(body, key):
    """A trimmed string field from the request, capped in length."""
    value = body.get(key, "")
    if not isinstance(value, str):
        raise ValueError(f"{key} must be text")
    return value.strip()[:MAX_FIELD_CHARS]


def _history(body):
    """Past chat turns plus the new question, validated."""
    turns = body.get("history", [])
    if not isinstance(turns, list):
        raise ValueError("history must be a list")
    history = [
        {"role": turn["role"], "content": str(turn["content"])[:MAX_FIELD_CHARS]}
        for turn in turns[-MAX_HISTORY_TURNS:]
        if isinstance(turn, dict) and turn.get("role") in ("user", "assistant") and turn.get("content")
    ]
    question = _text(body, "question")
    if not question:
        raise ValueError("Type a question first.")
    return history + [{"role": "user", "content": question}]


def _feature_job(body):
    """(history, instructions, report model) for one feature run."""
    feature = FEATURES_BY_NAME.get(body.get("feature"))
    if feature is None:
        raise ValueError("Unknown feature.")
    business, area = _text(body, "business"), _text(body, "area")
    if not business or not area:
        raise ValueError("Fill in your business and neighborhood first.")
    question = feature.build_question(business, area, _text(body, "extra"))
    return [{"role": "user", "content": question}], instructions_for(feature.NAME), feature.Report


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self'; style-src 'self'")
        super().end_headers()

    def do_GET(self):
        if self.path == "/api/status":
            ready = bool(config.available_providers()) and bool(os.environ.get("TAVILY_API_KEY"))
            return self._json({"ready": ready})
        if self.path == "/favicon.ico":  # no favicon; answer quietly instead of logging a 404
            self.send_response(HTTPStatus.NO_CONTENT)
            return self.end_headers()
        return super().do_GET()

    def do_POST(self):
        if self.path not in ("/api/run", "/api/ask"):
            return self.send_error(HTTPStatus.NOT_FOUND)
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > MAX_BODY_BYTES:
                raise ValueError("Request too large.")
            body = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(body, dict):
                raise ValueError("Bad request.")
            if self.path == "/api/run":
                history, instructions, report = _feature_job(body)
            else:
                history, instructions, report = _history(body), "", None
        except (ValueError, json.JSONDecodeError) as error:
            return self._json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
        providers = config.available_providers()
        if not providers or not os.environ.get("TAVILY_API_KEY"):
            return self._json({"error": "Add TAVILY_API_KEY and ANTHROPIC_API_KEY to .env, then restart."},
                              HTTPStatus.SERVICE_UNAVAILABLE)
        self._stream(providers[0], history, instructions, report)

    def _stream(self, provider, history, instructions, report):
        """Send progress as newline-delimited JSON, one event per line."""
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.close_connection = True

        def send(event, data):
            self.wfile.write((json.dumps({"event": event, "data": data}) + "\n").encode())
            self.wfile.flush()

        def on_event(event, data):
            if event == "search_start":
                send("search_start", data)
            elif event == "search_done":
                send("search_done", {"query": data["query"], "count": len(data["results"])})
            elif event == "report":
                send("report", data)

        try:
            answer, searches = run_agent(provider, history, on_event, instructions=instructions, report=report)
            sources = [{"title": r["title"], "url": r["url"]} for s in searches for r in s["results"]]
            send("done", {"answer": answer, "sources": sources})
        except anthropic.APIError as error:
            log.exception("Model API error")
            send("error", f"{provider} API error: {error.message}")
        except (BrokenPipeError, ConnectionResetError):
            log.info("Browser closed the connection")
        except Exception:  # last line of defence: report, don't crash the server
            log.exception("Agent run failed")
            send("error", "Something went wrong. Check your internet connection and try again.")

    def _json(self, payload, status=HTTPStatus.OK):
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main():
    logging.basicConfig(level=logging.INFO)
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"Main Street Helper web: http://localhost:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()

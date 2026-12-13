"""HTTP API for any front end. Long runs stream their progress as JSON lines.

    .venv/bin/uvicorn clarity.api:app --port 8000

Streaming endpoints send one JSON object per line, then end with a result or an error:
  {"type": "round", "data": {"n", "max"}}     a request to Claude starts; past max, results are being handed in
  {"type": "text", "data": "..."}             the reply written so far
  {"type": "note", "data": "..."}             a finished reply that leads to tool calls
  {"type": "search_start", "data": "label"}   a tool call starts
  {"type": "search_done", "data": {...}}      it finished: {"query", "cached", "results": [{"title", "url", "snippet"}]}
  {"type": "usage", "data": {...}}            tokens for one reply
  {"type": "report", "data": {...}}           the structured results, before the job's own last checks
  {"type": "result", "data": {...}}           the end: for a job, {"answer", "report", "searches", "usage", "pages_read"}
  {"type": "error", "data": "message"}        the end, when something went wrong
Closing the connection cancels the run.
"""
import json
import os
import queue
import threading
from typing import Literal

import anthropic
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from . import config, plan, profile
from .agent import Cancelled
from .engine import run_job
from .jobs import JOBS
from .jobs.base import Business

TEXT = 2000  # longest text field accepted

app = FastAPI(title="Clarity API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class BusinessIn(BaseModel):
    name: str = Field(min_length=1, max_length=TEXT)
    area: str = Field(min_length=1, max_length=TEXT)
    details: str = Field("", max_length=TEXT)
    stage: Literal["running", "idea"] = "running"
    link: str = Field("", max_length=TEXT)

    def build(self):
        return Business(**self.model_dump())


class JobIn(BaseModel):
    business: BusinessIn
    extra: str = Field("", max_length=TEXT)
    options: dict[str, bool] = {}
    earlier: dict[str, dict] = {}  # other jobs' reports, such as {"competitors": {...}} for Outreach


class LinkIn(BaseModel):
    link: str = Field(min_length=1, max_length=TEXT)


class PlanIn(BaseModel):
    business: BusinessIn
    report: dict  # the feasibility report


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=20000)


class ChatIn(PlanIn):
    question: str = Field(min_length=1, max_length=TEXT)
    history: list[Turn] = Field([], max_length=20)
    plan: str = Field("", max_length=20000)


def _stream(work):
    """Run work(on_event, cancel) in a thread and stream its events, then its result, as JSON lines."""
    events, cancel, done = queue.Queue(), threading.Event(), object()

    def worker():
        try:
            events.put({"type": "result", "data": work(lambda e, d: events.put({"type": e, "data": d}), cancel)})
        except Cancelled:
            pass
        except anthropic.APIError as error:
            events.put({"type": "error", "data": f"Claude API error: {error.message}"})
        except Exception as error:  # report it to the screen instead of dropping the connection
            events.put({"type": "error", "data": f"Something went wrong: {type(error).__name__}"})
        finally:
            events.put(done)

    def lines():
        threading.Thread(target=worker, daemon=True).start()
        try:
            while (event := events.get()) is not done:
                yield json.dumps(event, default=str) + "\n"
        finally:  # the client went away or the run ended
            cancel.set()

    return StreamingResponse(lines(), media_type="application/x-ndjson")


@app.get("/api/health")
def health():
    return {"ok": bool(config.available_providers() and os.environ.get("TAVILY_API_KEY"))}


@app.get("/api/jobs")
def jobs():
    """Each job's title, button, text box and switches, so a screen can draw its forms."""
    return [job.describe() for job in JOBS.values()]


@app.post("/api/jobs/{name}")
def start_job(name: str, body: JobIn):
    if name not in JOBS:
        raise HTTPException(404, "No such job")

    def work(on_event, cancel):
        result = run_job(
            name, body.business.build(), body.extra, body.options, body.earlier, on_event=on_event, cancel=cancel,
        )
        return {
            "answer": result.answer, "report": result.report, "searches": result.searches, "usage": result.usage,
            "pages_read": result.pages_read,
        }

    return _stream(work)


@app.post("/api/profile")
def read_profile(body: LinkIn):
    """Read a business from its website or Google Maps link, to fill in the profile."""

    def work(on_event, cancel):
        found, searches = profile.read_business(body.link, on_event=on_event, cancel=cancel)
        return {"profile": found, "searches": searches}

    return _stream(work)


@app.post("/api/plan")
def make_plan(body: PlanIn):
    def work(on_event, cancel):
        return {"plan": plan.write_plan(body.business.build(), body.report, on_event=on_event, cancel=cancel)}

    return _stream(work)


@app.post("/api/chat")
def chat(body: ChatIn):
    """A follow-up question about the feasibility results and the business plan."""

    def work(on_event, cancel):
        answer, searches = plan.follow_up(
            body.business.build(), body.report, [t.model_dump() for t in body.history], body.question, body.plan,
            on_event=on_event, cancel=cancel,
        )
        return {"answer": answer, "searches": searches}

    return _stream(work)

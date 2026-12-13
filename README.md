# Main Street Helper: your resident SDR

Big companies have teams of sales development reps (SDRs) backed by tools like Apollo, ZoomInfo and Clay. A one-person business has none of that. Main Street Helper gives the owner a resident SDR: it finds where their customers will be, sizes up the competition, and writes the first message. Every fact comes with a source link.

## Why
Small business owners work 18-hour days with nobody doing sales or marketing. They hear about street fairs and markets after they're over, and they don't have time to research competitors or write pitches.

## What your SDR does
- **Prospecting (Events):** finds 5 real upcoming local events where the owner's customers will be, with working links and no guessed dates.
- **Account research (Market):** a competitor table with prices, or "not found", plus 3 gaps the owner can use, each with a source.
- **First touch (Outreach):** drafts a message to an event organizer in one click, like a good SDR's first email. It has one specific detail, a clear ask and no made-up facts.

## Built with
- Claude for reasoning and writing
- Tavily Search for live web research
- Streamlit for the app

## Demo
[Watch the 90-second demo](docs/demo/Clarity_demo.mp4): checking an idea, finding events, sizing up competitors and drafting outreach in the live app.


https://github.com/user-attachments/assets/c579467f-6663-4c85-b1a7-7c028cc1e25c



## How the backend works
- **One-minute video:** [docs/explainers/video/clarity-in-one-minute.mp4](docs/explainers/video/clarity-in-one-minute.mp4) walks through all four tools.


https://github.com/user-attachments/assets/a418a912-cf06-4a8a-84ae-3d3a16571ca7


- **Step-by-step animations:** open these in a browser: [Feasibility](docs/explainers/feasibility.html), [Events](docs/explainers/events.html), [Competitors](docs/explainers/competitors.html), [Outreach](docs/explainers/outreach.html).

## Run it
    git clone https://github.com/maherjames89/Claude-Build-Event-Dec-2026
    cd Claude-Build-Event-Dec-2026
    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    cp .env.example .env   # add TAVILY_API_KEY and ANTHROPIC_API_KEY
    .venv/bin/streamlit run app.py

## Quality checks
Test cases are in evals/cases.jsonl, with at least one per feature. They check that answers cite sources, use only what was searched, and never invent dates, prices or contacts. Run one with:

    python -m evals.run --only <id>

## What's next: the full SDR loop
- Send the drafted emails from the app
- Follow-up sequences when an organizer doesn't reply
- A simple pipeline of who was contacted and who replied
- Find nearby businesses to partner with
- Alert the owner when a new local event appears
- Connect the shop's sales system for follow-ups and coupons to past customers

## Team
Seattle Build Day, Main Street track: Maher James (lead), Ruthika (events), Joe (market), Satish ChamyVelumani (demo and quality), Erika (outreach).

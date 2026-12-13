# Clarity: your resident SDR

Big companies have teams of sales development reps (SDRs) backed by tools like Apollo, ZoomInfo and Clay. A one-person business has none of that. Clarity gives the owner a resident SDR: it checks whether an idea can work, finds where their customers will be, sizes up the competition, and writes the first message. Every fact comes with a source link.

Clarity started as "Main Street Helper" at the Claude × Tavily Build Day in Seattle (December 12, 2026).

## Why
Small business owners work 18-hour days with nobody doing sales or marketing. They hear about street fairs and markets after they're over, and they don't have time to research competitors or write pitches.

## What your SDR does
- **Start from a link:** paste the shop's website or Google Maps link and Clarity fills in the business profile.
- **Test an idea (Feasibility):** a verdict on five factors (demand, competition, startup costs, rules and permits, pricing), real costs from official pages and how often they're paid, what locals say, and cheap ways to test the idea first. It answers the owner's own question too, such as "could I start at farmers markets?".
- **Prospecting (Events):** real upcoming local events where the owner's customers will be, ranked by what the owner says matters ("weekends only, under $75"), with the fee, deadline and how to apply, each linked to its source. No guessed dates.
- **Account research (Competitors):** nearby competitors with prices, praise and complaints, and a price check of up to 4 of the owner's own items against theirs. A price that isn't published says "not found". An optional price watch flags changes since the last run.
- **First touch (Outreach):** drafts a message to an event organizer, like a good SDR's first email: one specific detail, a clear ask and no made-up facts. It reads the organizer's own recent public posts for a hook and lists what to check before paying.
- **Plan:** turns any result into a short action plan, and answers follow-up questions about it.

## Built with
- Claude for reasoning and writing
- Tavily for live web research: Search, Extract, Map, Crawl and Research
- FastAPI for the backend API
- React, TypeScript and Vite for the web app

## Demo
[Watch the 80-second demo](docs/demo/clarity-web-demo.mp4), with voice-over: setting up a shop from its link, finding events, drafting the organizer email, sizing up competitors, testing a new idea and turning it into a business plan. Captions: [clarity-web-demo.srt](docs/demo/clarity-web-demo.srt).

## How the backend works
- **Two-minute explainer:** [how-clarity-works.mp4](docs/explainers/video/how-clarity-works.mp4), with voice-over and [captions](docs/explainers/video/how-clarity-works.srt), shows how Claude and Tavily work together: the shared tool loop, the link checks, and what each job searches and reads. The animation it was rendered from is [how-clarity-works-scenes.html](docs/explainers/video/how-clarity-works-scenes.html).
- **Step-by-step animations from the event day:** open these in a browser: [Feasibility](docs/explainers/feasibility.html), [Events](docs/explainers/events.html), [Competitors](docs/explainers/competitors.html), [Outreach](docs/explainers/outreach.html). They show the first version, built on December 12.

## Run it
    git clone https://github.com/maherjames89/Claude-Build-Event-Dec-2026
    cd Claude-Build-Event-Dec-2026
    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # tested on Python 3.12
    cp .env.example .env   # add TAVILY_API_KEY and ANTHROPIC_API_KEY
    .venv/bin/uvicorn clarity.api:app --port 8000   # the API

Then, in a second terminal, the web app (needs Node 20+):

    cd web && npm install && npm run dev        # open http://localhost:5173

`npm run dev:mock` replays recorded runs instead, with no API keys or credits.

## Code layout
All the work happens in `clarity/`, in three shared layers. A job only describes itself.

| Layer | File | Does |
|---|---|---|
| Tavily | `clarity/tavily.py`, `clarity/cache.py` | The only code that calls Tavily: Search, Extract, Map, Crawl and Research, with one client and one SQLite cache that expires old answers and shares a fetch between runs asking the same thing |
| Tools | `clarity/tools.py` | Every tool Claude can call, built on the Tavily layer. Jobs pick tools by name. Page-reading tools only open sites that already came up in the run |
| Agent | `clarity/agent.py` | One function that runs Claude with tools: all the tool calls of a turn run at once, progress streams, the round limit holds and a run can be cancelled |
| Jobs | `clarity/jobs/*.py` + `prompts/*.txt` | Each job is a question, a report shape, its tool names and switches, and any checks of its own |
| Engine | `clarity/engine.py`, `clarity/grounding.py` | Runs any job, then checks every link in its report against the pages its tools really returned |
| API | `clarity/api.py` | `GET /api/jobs`, `POST /api/jobs/{name}`, `/api/profile`, `/api/plan`, `/api/chat`. Long runs stream JSON lines; closing the connection cancels the run |
| Profile and plan | `clarity/profile.py`, `clarity/plan.py` | Reads a business from its link; writes the action plan and answers follow-ups |
| Web app | `web/` | React front end. It only talks to the API |

More on the web app: [web/README.md](web/README.md).

To add a job, write `clarity/jobs/<name>.py` with a `JOB` and list it in `clarity/jobs/__init__.py`. The price watch also runs on its own: `python -m clarity.watch "Cupcake shop" "Ballard, Seattle"`.

## Quality checks
Test cases are in `evals/cases.jsonl`, for Events, Competitors and Outreach, plus general checks (known facts, recent news, made-up products, prompt injection). They check that answers cite sources, use only what was searched, and never invent dates, prices or contacts. Run them all, or one by id:

    .venv/bin/python -m evals.run
    .venv/bin/python -m evals.run --only <id>

Separately, every job's report goes through a link check before it's shown: each link must match a page the tools really returned, or it's removed.

## What's next: the full SDR loop
- Send the drafted emails from the app
- Follow-up sequences when an organizer doesn't reply
- A simple pipeline of who was contacted and who replied
- Find nearby businesses to partner with
- Alert the owner when a new local event appears (prices are already watched)
- Save results in the web app (the Saved page is not built yet)
- Connect the shop's sales system for follow-ups and coupons to past customers

## Team
Seattle Build Day, Main Street track: Maher James (lead), Ruthika (events), Joe (market), Satish ChamyVelumani (demo and quality), Erika (outreach).

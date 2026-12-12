# Main Street Helper: team plan

A one-person business gets its own sales and marketing helper: find local events, see the market, draft outreach.
Track: **Main Street**. Submission closes **1:00 PM**. Our product is frozen at **12:30**.

## Get started (10 minutes, everyone)

```bash
git clone https://github.com/maherjames89/Claude-Build-Event-Dec-2026
cd Claude-Build-Event-Dec-2026
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env      # add TAVILY_API_KEY and ANTHROPIC_API_KEY; never commit .env
.venv/bin/streamlit run app.py
git switch -c <your-branch>
```

## Who does what

Edit only your own files, so merges stay clean.

| Person | Branch | Files | Done when |
|---|---|---|---|
| 1. Lead | `lead` | `app.py`, `backend/*.py`, `requirements.txt` | Branches merged, app runs on one laptop, events can be passed to Outreach in one click |
| 2. Events | `events` | `backend/features/events.py`, `prompts/events.txt`, `frontend/events.py` | 5 real upcoming Ballard events with working links and no guessed dates |
| 3. Market | `market` | `backend/features/competitors.py`, `prompts/competitors.txt`, `frontend/competitors.py` | Competitor table with prices or "not found", and 3 sourced gaps |
| Feasibility (unassigned; Lead until someone takes it) | `feasibility` | `backend/features/feasibility.py`, `prompts/feasibility.txt`, `frontend/feasibility.py` | A verdict with 5 rated factors, real costs from official pages, and cheap ways to test the idea |
| 4. Outreach | `outreach` | `backend/features/outreach.py`, `prompts/outreach.txt`, `frontend/outreach.py` | A message you would really send, with no made-up facts |

Each feature has three parts: `Report` in the backend file is the shape of the results Claude hands back, `prompts/` says what to look for, and `frontend/` draws the results. If you add a field to `Report`, show it in your `frontend/` file. Shared helpers are in `frontend/common.py` (Lead owns it).
| 5. Demo and quality | `demo` | `evals/cases.jsonl`, `README.md`, video, form | 1 eval case per feature passes, video recorded, form submitted |

To test one feature, add a case to `evals/cases.jsonl` with `"feature": "events"` (or `competitors`, `outreach`), then run `python -m evals.run --only <id>` with the venv active.

## Timeline

| Time | What |
|---|---|
| 10:30 to 10:45 | Clone, run, pick roles. Person 5 writes down the demo story |
| 10:45 to 11:30 | Each person improves their feature |
| 11:30 | **Merge 1.** Everyone pushes, Lead merges, all pull |
| 11:30 to 12:00 | Fix what breaks. Try two other businesses (food cart, barber) |
| 12:00 | **Merge 2.** Only bug fixes after this |
| 12:30 | **Freeze.** Usable product on main |
| 12:30 to 12:50 | Record the video (2 minutes or less), submit the form |

Push your work: `git add <your files> && git commit -m "..." && git push -u origin <your-branch>`

## Win the judging (each scored 1 to 5; ties go to local impact)

- **Local impact:** open with the owner's story: works 18-hour days, no marketing person, hears about fairs too late.
- **It works:** demo one path only, run it once beforehand so searches are cached.
- **Real Claude + Tavily:** show the live searches and the source links.
- **Demo clarity:** type the business, find an event, draft the message to its organizer. Then competitors.

The slides say the best projects stack two or three Tavily skills. We use Search now. If time allows, add Extract to read organizer pages (lead adds the tool in `backend/tools.py`).

## Not today

Sending email, the sales system, cameras, accounts, a database. Mention them as "what's next".

## Submission form needs

Team name and members, LinkedIn links, track, Tavily skills used, repo URL, 2 to 3 sentences, demo video, OK to share.

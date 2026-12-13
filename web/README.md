# Clarity web

The new web front end for Clarity: Vite + React + TypeScript, plain CSS, React Router. It talks to the FastAPI
backend in `clarity/api.py`. The design spec is `docs/design/` (read its README first).

## Run it

```sh
# 1. The API, from the repo root (needs ANTHROPIC_API_KEY and TAVILY_API_KEY in .env)
.venv/bin/uvicorn clarity.api:app --port 8000

# 2. The web app
cd web
npm install
npm run dev          # http://localhost:5173, /api is proxied to :8000
npm run dev:mock     # no API needed: replays recorded runs (events and outreach only)
npm run build        # type-check + production build into dist/
npx oxlint src       # lint
```

Mock mode (`VITE_MOCK=1`) replays `src/api/mock-data.json`, recorded from real runs. To record another job, save
its stream (`curl -sN -X POST localhost:8000/api/jobs/<name> -H 'content-type: application/json' -d '{...}'`),
drop the `text` and `usage` lines, and add the lines under the job's name. Mock data is never in a production build.

## Folder layout

```
src/
  main.tsx, App.tsx        entry and routes
  routes.ts                every path; link with paths.x, never a string literal
  api/
    types.ts               request, stream-event and report types (mirror clarity/jobs/*.py)
    client.ts              runJob, readProfile, writePlan, askFollowUp, getJobs; streaming + cancel
    mock.ts, mock-data.json
  state/
    store.ts               tiny store: createStore + useStore (localStorage-backed when given a key)
    profile.ts             the owner's profile (useProfile, saveProfile, toBusiness)
    saved.ts               saved results, newest first (useSaved, saveResult, findResult)
    run.ts                 the one page-level run (startRun, stopRun, useRun); survives page changes
    progress.ts            stream events -> steps / current search / pages read; plainLabel, shortUrl
  lib/
    sources.ts             isMissing, SourceIndex (numbers sources per page)
    tips.ts                tipKind: label colour for a plain-text tip
  components/
    AppShell.tsx           sidebar (business and idea variants), Page, PageHeader
    Facts.tsx              Fact, SourceChip, SourceLine, NotFound, WithPlaceholders
    Suggestion.tsx         Suggestion panel, ScoreBadge, FactLegend
    Tag.tsx                Tag (conflict / missing / stall / check), CheckChip
    Inputs.tsx             TextField (with mic), MicButton
    Modal.tsx              the popup (Esc, focus trap, scroll lock)
    JobCard.tsx            Home's job cards
    ProfileForm.tsx        plain profile form until Welcome is built
    Icons.tsx              inline stroke icons and the logo
  pages/
    Running.tsx            live run, for any job (copy per job in RUN_COPY)
    events/                the reference flow: EventsPage, EventsStart, EventsResult, EmailDraft
    NotBuilt.tsx           placeholder for pages not built yet
  styles/
    tokens.css             design tokens (README "Visual style"), as CSS variables
    app.css                every shared class
```

## How to build a page

Use `pages/events/` as the worked example. The remaining pages are Welcome (`Main` / `MainIdea`), Home (`Home` /
`HomeIdea`), Competitors, Idea test result (`IdeaResult`) and Business plan (`Plan`).

1. **Route.** Add the path to `routes.ts`, a component under `pages/`, and replace the `NotBuilt` route in `App.tsx`.
   If the page shows a job's result, set `resultPath[job]` in `routes.ts` so the live-run page goes there when done.
2. **Layout.** Return `<Page>` with a `<PageHeader title lede aside>` first. The sidebar comes from `AppShell`. Copy
   sizes and copy from the `.dc.html` file; take colours only from `tokens.css` variables or `app.css` classes.
   Use `flex-wrap` and `.grid-cards` (auto-fit) so it works at phone width.
3. **Facts** (anything a source states: date, fee, price, address): `<Fact value={x} url={sourceUrl} sources={sources} />`.
   Create one `const sources = new SourceIndex()` per block, call `sources.number(url)` for its URLs before
   rendering `<SourceLine items={sources.list()} />`. A fact without a URL gets no chip; never invent one.
4. **Missing values:** `Fact` shows `NotFound` automatically when `isMissing(value)` ("", "not found",
   "Not published", "not given"). Pass `missing="Not found"` or `"Not published"` to choose the words. Inline
   missing text: `<NotFound>fee not published</NotFound>`. Never show 0, "N/A" or a guess.
5. **Suggestions** (score, verdict, rating, pros/cons, pitch, next step: anything Clarity judges):
   `<Suggestion>` (label "Clarity suggests", or `label="Clarity suggests · why this angle"`) or `<ScoreBadge>`.
   Never put a sourced fact inside a Suggestion, and never style a suggestion green.
6. **Thin evidence:** say it out loud with amber (`.warn`, `<Tag kind="conflict">`) or grey (`<Tag kind="missing">`).
7. **Placeholders** only the owner knows: `<WithPlaceholders text={...} />` turns `[brackets]` orange.
8. **Running a job:** `startRun(job, { business: toBusiness(profile), extra, options })`, then
   `navigate(paths.run(job))`. The live-run page streams progress, offers Stop, and on success saves the result and
   goes to `resultPath[job](id)`. Add the job's copy to `RUN_COPY` in `pages/Running.tsx`. Read results with
   `findResult(useSaved(), job, id)`; the report is typed (`ReportByJob[job]`).
9. **Small runs inside a page** (a popup, the plan, chat): call `runJob` / `writePlan` / `askFollowUp` directly
   with your own `AbortController`; fold events with `nextProgress`. Abort on unmount. See `EmailDraft.tsx`.
10. **Nothing is sent for the owner.** Drafts get Copy and Open in Mail / Open the form only.
11. **Accessibility:** real `<button>`/`<a>`, every input labelled (`TextField` does it), 44px targets
    (`.btn`, `.pill`, `.icon-btn` already are), visible focus comes from `:focus-visible` in `app.css`. Icons are
    `aria-hidden`; give the control an `aria-label`.

Saved results and the profile live in `localStorage` (`clarity.saved`, `clarity.profile`); there are no accounts.

## Known gaps in the backend (for the design)

- The live run can't show "found so far" events or the must-have chips: events and preferences only arrive with the
  final report. The page shows pages read so far and the owner's own words instead.
- The run has no real progress measure; the bar is an estimate from search rounds.
- Distance is a category ("In the neighborhood", "Nearby neighborhood", "Farther away"), not miles, so the
  "Within 3 miles" filter is "Nearby".
- Every fact on an event has one source (`event.url`); there is no per-field source, so all chips on an event share
  one number.
- Outreach `tips` are plain strings, so their Conflict / Not found / At the stall labels are guessed from the words
  (`lib/tips.ts`). Outreach has no "why this angle" field, and `send_to` has no source URL of its own.
- The event `photo` is sometimes a generated social card (text image) rather than a photo.

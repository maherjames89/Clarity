# Backend handover: what the new web front end needs from `clarity/`

The new web front end in `web/` (Vite + React + TypeScript) is built from the design in `docs/design/`. It talks to `clarity/api.py`. Every screen works with what the API returns today. Where the design asks for more than the API gives, the front end falls back to something simpler. This note lists those places, most important first, so the backend can close them.

## Ground rules for any change

- **Add fields; don't rename or remove them.** The front end reads the current shapes (`web/src/api/types.ts` mirrors every `Report`). If a field must change, update `types.ts` and the page that reads it in the same change.
- **New fields need defaults** (`default=` / `default_factory=`), so old saved results in the browser's localStorage still load.
- **Keep the product rules:**
  - Every fact carries the URL it came from.
  - Missing means `"not found"` / `"Not published"`, never a guess.
  - Judgments (scores, verdicts, advice) stay separate from sourced facts.
- **`clarity/grounding.py` checks URLs against pages the tools returned.** Any new URL field should go through the same check.
- **Testing without credits:** `cd web && npm run dev:mock` replays recorded or hand-made responses from `web/src/api/mock-data.json`. After a backend change, record one real response and replace the matching fixture there. The fixtures marked HAND-MADE (competitors, feasibility, profile, plan, chat) were guessed from the Pydantic models and have never been checked against a real run.

## Status (Dec 13): done in the backend

Every addition below has a default, and `web/src/api/types.ts` has the new fields, all optional. The pages don't read them yet. The four job fixtures in `mock-data.json` are now real recordings with the new fields.

| # | Gap | Done |
|---|---|---|
| 1 | Prices for several items | `competitors.Report.items` (`Item`, `ItemPrice`) as proposed. The owner's items come from the job's text box ("vanilla cupcake $5, box of 6 $27"). A `not_published` price has `url: ""`. Code sets `position` to `unknown` unless the owner gave a price and 2 competitors' prices were found. |
| 2 | One source per fact | Events: `fee_url`, `deadline_url`, `how_to_apply_url`. Competitors: `price_url`, `reviews_url`. Feasibility: `risk_urls` (same order as `risks`). Outreach: `send_to_url`. The grounding check now also covers every `*_url` and `*_urls` field. |
| 3 | Feasibility uses `extra` | Yes, as "What I most want to know". The job now also has an `input_label`. |
| 4 | Typed outreach tips | `tip_items: [{kind, text, url}]` plus `angle`. `tips` stays and always holds the same texts. |
| 5 | Cost frequency | `Cost.frequency`, `"not found"` unless a source says |
| 6b | Real progress | New stream event `{"type": "round", "data": {"n", "max"}}`. `n > max` means Claude is handing in results. |
| 7 | Smaller items | `pages_read` in the job result. `Competitor.distance`. The photo filter now skips generated share cards (`opengraph`, `/api/og/`), maps and thumbnails. The `clarity/api.py` docstring lists every stream event. |

Not done yet: 6a (names found while the run is going) and 6c (must-haves sent early). Both need a new tool Claude calls mid-run.

## Gaps, by priority

### 1. Competitors: prices for several items (biggest gap)

The design (`docs/design/screens/Competitors.dc.html`) has item tabs for businesses that sell many things, such as a restaurant. Each tab is a price table: every competitor's price for that item, matched as same item, closest match, not on the menu or not published. Today `competitors.py` compares one `compared_item`, with one `price` string per competitor. So the front end shows a single price row and has no tabs or "Edit items" button.

Proposed addition to `competitors.Report` (keep `compared_item`, `price_check` and `Competitor.price` for now):

```python
class ItemPrice(BaseModel):
    competitor: str                  # matches Competitor.name
    price: str                       # "$4.75 each", or "not found"
    match: Literal["same", "closest", "not_on_menu", "not_published"]
    matched_item: str = ""           # what they actually sell, when match == "closest"
    url: str = "not found"           # the page showing this price

class Item(BaseModel):
    name: str                        # "Vanilla cupcake"
    unit: str = ""                   # "each", "box of 6"
    owner_price: str = "not given"
    prices: list[ItemPrice] = Field(default_factory=list)
    position: str = "unknown"        # "below" | "in line" | "above" | "unknown"

items: list[Item] = Field(default_factory=list, description="Up to 4 items the owner sells, each compared across competitors")
```

- The owner's items could come from `extra` / options (the "Edit items" picker) or from the profile.
- **Front end afterwards:** `web/src/pages/competitors/CompetitorsResult.tsx` adds the tabs; `CompetitorsStart.tsx` adds the item picker.

### 2. One source per fact instead of one per row

Today each event, competitor, gap and channel has a single `url`. So every fact on a card shares one source number, and a fee from a different page than the date can't be cited correctly.

- **Events:** add optional `fee_url`, `deadline_url` and `how_to_apply_url` to `Event` (default `""`, meaning "same as `url`").
- **Competitors:** `price_url`, plus per-item URLs from section 1. Reviews (`praise` / `complaints`) could get `reviews_url`.
- **Feasibility:** `risks` is `list[str]` with no sources. Make it a list of `{risk, url}`, or add `risk_urls: list[str]`.
- **Outreach:** `send_to` has no URL of its own. Add `send_to_url`.

The front end already numbers sources per block (`SourceIndex` in `web/src/components/Facts.tsx`), so extra URLs show up as extra chips with no layout work.

### 3. Feasibility ignores the owner's question

`feasibility.build_question(business, extra)` uses only `business.name` and `business.area`, and drops `extra`. On the idea path, Home's ask box ("Could I sell at farmers markets first?") is sent as `extra`. As a workaround, the front end currently folds it into `details`. Fix: include `extra` in the question when it isn't empty, as `competitors.py` and `outreach.py` do.

### 4. Outreach tips have no type

`outreach.Report.tips` is `list[str]`. The design tags each tip as **Conflict** (sources disagree), **Not found** (couldn't confirm) or **At the stall** (ask in person). Today the front end guesses the tag from the wording (`web/src/lib/tips.ts`). The design also has a "Why this angle" line that the report doesn't produce.

Proposed:

```python
class Tip(BaseModel):
    kind: Literal["conflict", "missing", "stall", "check"]
    text: str
    url: str = ""
tips: list[Tip]
angle: str = ""   # why this pitch fits this event, one sentence (a judgment, not a fact)
```

Changing `tips` from `list[str]` is a breaking change. Either add `tip_items: list[Tip]` alongside `tips`, or change both sides together. Front-end readers: `web/src/pages/events/EmailDraft.tsx` and `web/src/lib/tips.ts`.

### 5. Feasibility costs: how often

The design's costs table has a "How often" column (one-time, monthly, per event). `Cost` has only `item`, `estimate` and `url`. Add `frequency: str = "not found"`.

### 6. Live run shows nothing found until the end

The live-run page (`web/src/pages/Running.tsx`) gets `text`, `note`, `search_start`, `search_done`, `usage` and finally `report` / `result` (see the docstring in `clarity/agent.py`). Events, competitors and must-haves arrive only with the final report. So the design's "Found so far" list became "Pages read so far", and the progress bar is a guess based on search rounds.

Options, cheapest first:
- **a.** Send `{"type": "found", "data": {"name": ..., "url": ...}}` whenever the agent records a candidate. This needs a small "note a candidate" tool, or parsing the `note` text.
- **b.** Send `{"type": "round", "data": {"n": 3, "max": job.max_rounds}}`, so the bar is real.
- **c.** For events, send the parsed `Preferences` (must-haves) as soon as they're known.

Even just (b) helps.

### 7. Smaller items

- **Pages read:** the final `result` doesn't say how many pages were read, so the saved result can't show "31 pages read". Add `pages_read` (count of `search_done` results) to the result payload.
- **Competitor distance:** the design shows how far each competitor is. There's no field for it; add `distance: str = "not found"` only if a source gives it.
- **Event photo:** `add_photos` sometimes sets a generated text card instead of a real photo. Return `""` when no real image is found, and let the front end draw its placeholder.
- **API docs:** list the `report` stream event in the docstring of `clarity/api.py` too. The client depends on it to show the "ranking" step.

## Not backend

The plan page (`web/src/pages/plan/`) aborts `/api/plan` when you leave the page, so returning writes the plan again. That's a front-end change (keep the run outside the page, as Events does), unless the backend should cache plans by profile.

## Where to look

| Need | File |
|---|---|
| What each screen shows | `docs/design/README.md`, `docs/design/screens/*.dc.html` |
| What the front end expects | `web/src/api/types.ts`, `web/src/api/client.ts` |
| Front-end notes on these gaps | `web/README.md` → "Known gaps in the backend" |
| Recorded responses for testing | `web/src/api/mock-data.json` |

# Clarity: UI design handoff

This folder holds the website design for Clarity, made from [the product brief](../product-brief.md). It is for whoever builds the new UI.

- **Live canvas (clickable):** https://claude.ai/artifact/QXuEtxmhofB5ZChmppmbr5. It only opens for the owner, so share screenshots if others need to see it.
- **Screen sources:** [`screens/`](screens/). Each file is one page, written as HTML with inline styles.
- **Layout of the canvas:** [`canvas.json`](canvas.json).

All business names, prices, dates and fees in the screens are **sample content**. They are not research results and must never ship.

## How to read the screen files

The files are written for the design tool, not a browser, so they won't open on their own. Read them as a precise spec:

- Markup inside `<x-dc>` is the page. Styles are inline; shared classes are in the `<helmet><style>` block at the top.
- `{{ name }}` is a value supplied by the script at the bottom of the file (`renderVals()`).
- `<sc-if value="…">` shows a block only when the value is true. `<sc-for list="…" as="item">` repeats a block for each item.
- `onClick="{{ handler }}"` is a click handler defined in the script.
- `href="Other.dc.html"` links to another screen.

## Visual style

| Token | Value | Used for |
|---|---|---|
| Background | `#F7F6F2` | Page |
| Surface | `#FFFFFF`, border `#E3E1DA` | Cards, tables |
| Ink | `#1A1C1E` | Text, primary buttons |
| Muted text | `#5C6066` | Secondary text (passes 4.5:1 on both grounds) |
| Fact green | `#1F6B4F` on `#E3F0EA` | Source chips, "same item", confirmed |
| Suggestion indigo | `#3B47A8` / `#2F3A94` on `#EEF0FB` | Anything Clarity suggests or rates |
| Warning amber | `#8A4B08` on `#FBF0E1` | Conflicts, placeholders, thin evidence |
| Missing grey | `#5C6066`, 1px dashed `#8A8D91` | "Not found", "Not published" |

- **Type:** Space Grotesk 600 for headings and big numbers; Inter 400/500/600 for everything else. Body text is 14–15px.
- **Shape:** cards use a 14–22px radius; buttons and inputs 10–14px; chips are fully rounded.
- **Touch targets** are at least 44px. Icons are inline stroke SVGs (2px stroke), never emoji.
- **Layout:** a 260px sidebar and fluid content up to 1040px wide. Everything wraps on narrow screens (flex-wrap and auto-fit grids).

## The rules every screen follows

These come from the brief's promises. They matter more than any single layout.

1. **Facts vs suggestions.** A fact (date, fee, price, address) is plain text followed by a small green numbered **source chip** that links to the page it came from. Anything Clarity judges (fit score, verdict, rating, pitch, next step) sits in an **indigo panel or label that says "Clarity suggests"**.
2. **Never guess.** A missing value shows as grey dashed "Not found" or "Not published", never a made-up number.
3. **Thin evidence is said out loud,** for example the amber "Too few matches to judge" on the price check, or the grey "thin evidence" rating on the idea test.
4. **Nothing is sent for the owner.** Email drafts have Copy and Open in Mail buttons only. Orange `[placeholders]` mark what only the owner knows.
5. **The owner stays in control.** Runs show plain-language steps and a Stop button. Stopping saves nothing half-finished.

## Shared pieces

- **Sidebar:** logo, profile card (business or "Your idea"), job links, Saved results. The business and idea paths order the jobs differently.
- **Job card:** icon tile, job name, the owner's question in quotes. The recommended job is the dark card.
- **Source chip** (`.src`): numbered, links to the source.
- **Suggestion panel:** indigo background with a small uppercase "Clarity suggests" label.
- **Email popup:** opened from any event. Shows To (published email or application form), Subject, a 50–100 word email with placeholders, Copy / Open buttons, and a side column with "why this angle", checks before paying, and sources.

## Screens

There are two paths, chosen on the welcome page.

### Path 1: running a business

| File | Screen | What it shows | Backend it needs (from the brief) |
|---|---|---|---|
| `Main.dc.html` | Welcome | Landing page; "Where are you starting from?" (business or idea); paste a link and confirm what Clarity read | Read the business from a link |
| `Home.dc.html` | Home | Ask box with mic; job cards (Find events, Size up competitors, Test a new idea); recent results | None beyond saved results (kept in the browser; there are no accounts) |
| `Running.dc.html` | Live run | Progress steps with the current search, results found so far, Stop | Start a job and stream its progress; cancel a run |
| `Events.dc.html` | Events result | Must-haves, filters (no new search), top pick with facts / checks / suggestion, other events; every event opens the email popup | Fetch the result; hand an event off to outreach |
| `EventsEmail.dc.html` | Email popup | The same page with the popup open, for reference | As above |
| `Competitors.dc.html` | Competitors | Multi-item price check (one bar per item, match labels), item switcher, competitors table, pitch, gaps, where locals look | Fetch the result |

### Path 2: starting from an idea

| File | Screen | What it shows | Backend it needs |
|---|---|---|---|
| `MainIdea.dc.html` | Welcome, idea selected | Idea in their own words, where, cheaper ways to start | Start the idea test |
| `HomeIdea.dc.html` | Home, idea path | Same layout; Test my idea first, then competitors and "find a market to test it" | None |
| `IdeaResult.dc.html` | Idea test result | Verdict, five rated factors, startup costs table, nearby prices, still unknown, risks, cheap tests | Fetch the result |
| `Plan.dc.html` | One-page plan | The plan document with placeholders, a form to fill the gaps, follow-up questions, download | Write the business plan; ask a follow-up question |

## Decisions made during the design

- **Website, not a phone app.** Pages are desktop-first but must still work on a phone.
- **No sign-in.** Price watch was removed because it needs an account. Saved results can live in the browser.
- **Outreach is not its own page.** It is a popup on Find events, opened from any event.
- **Price check compares several items,** so it works for businesses with a menu. Competitor prices are labelled "same item", "closest match" (Clarity's call, kept out of the range) or "not on their menu".
- **Map of competitors:** left out for now; to add later.

## Not designed yet

- The live-run screen for the idea test and competitors (reuse the events one).
- Saved results page.
- Edit profile, and the "Edit items" picker for the price check.
- Empty, error and "nothing found" states.
- Phone-width checks of every page.

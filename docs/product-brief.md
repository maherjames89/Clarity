# Clarity: product brief

*For the UI/UX redesign and the backend rearchitecture. This brief describes what Clarity does and promises, not how the first Streamlit screens looked. Treat the current layout as a prototype, not a reference.*

## The idea in one line

Clarity gives a one-person local business the research and sales help a bigger company gets from an analyst and a sales rep, and every answer shows where it came from.

## Who it's for

- **The owner of a running business:** a home baker, barber, food cart, candle maker or small shop. They're busy, often on a phone, and they don't have time to read twenty websites. They want more customers this season.
- **Someone with an idea:** a person who hasn't opened yet. Before they spend money, they want to know whether the idea can work, here, now.

Both are smart but not technical. They don't know what "Tavily" or "an agent" is, and they shouldn't need to.

## What they come for

| They ask | Clarity's job | What they leave with |
|---|---|---|
| "Is this idea worth my money?" | **Test an idea** | A plain verdict, five rated factors, real costs and permit rules, cheap ways to test it first, and then a one-page business plan |
| "Where can I sell next?" | **Find events** | Upcoming markets, fairs and pop-ups that suit them, ranked by fit, with dates, fees and how to apply |
| "Who am I up against, and what do they charge?" | **Size up competitors** | Nearby rivals, their prices compared with yours, gaps you could fill, where local customers look, and a one-line pitch |
| "How do I get a spot?" | **Draft outreach** | A short first email to an organizer, ready to edit and send yourself, plus what to check before paying |

A running business starts with events, competitors and outreach, and tests new ideas last. Someone with an idea starts with the idea test.

## Promises (these shape every screen)

1. **Every claim is sourced.** Each fact links to the page it came from. If a source doesn't say it, Clarity says "not found" or "not published". It never fills the gap with a guess.
2. **Facts and advice look different.** What a source states, such as a date, a fee or a price, is kept apart from what Clarity suggests, such as a fit score, pros and cons or a strategy. The owner should always be able to tell which is which.
3. **Thin evidence is said out loud.** A weak signal gets a neutral rating and a note, not a confident answer.
4. **Nothing is sent for the owner.** Clarity drafts and the owner sends. Contacts come only from what an organization publishes for that purpose. Customers are contacted only if they opted in.
5. **The owner stays in control.** Long runs show what's happening ("Searching: Ballard winter markets"), can be cancelled, and leave nothing half-saved when stopped.

## The business profile

The owner tells Clarity about themselves once, and every job reuses it:

- Name and type of business (for example "Ballard Cupcake Co., a cupcake shop")
- Neighborhood and city
- Optionally, in their own words: what they sell, their prices, and what they want right now
- **Shortcut:** paste a website or Google Maps link and Clarity reads the business and fills in the profile for the owner to check

Typing should feel optional. Speaking (dictation) is a real way people will use this.

## Each job in more detail

### Test an idea
- **In:** the profile; the idea and any cheaper way to start, such as markets or a shared kitchen.
- **Work:** broad research on demand, what locals say on Reddit, Nextdoor and Yelp, official permit and fee pages, and nearby prices.
- **Out:**
  - a verdict
  - five factors rated 1 to 5, each with a reason: demand, competition, startup costs, rules and permits, pricing
  - the startup costs found, with sources
  - nearby prices for the same unit
  - risks and cheap tests
  - what's still unknown
- **Then:** "Turn this into a business plan" writes one page built only on real numbers. Missing numbers show as [placeholders] with a note on how to get each one. The plan can be downloaded, and the owner can ask follow-up questions or add their own numbers.

### Find events
- **In:** the profile, plus what matters to them in their own words ("weekends only, indoor, tables provided, at least three weeks to prepare").
- **Work:** turns those words into must-haves and nice-to-haves, then searches event sites, organizer pages and social posts, where vendor calls often appear, over the next 90 days.
- **Out:** up to 6 events, ranked. Each has:
  - **facts:** name, date, place, fee, deadline, how to apply, application status, a link to the source, and a photo from its own page or an illustration that fits its theme
  - **a check per preference:** confirmed, not confirmed or does not meet
  - **advice, marked as advice:** fit score out of 10, why it fits, pros and cons, questions for the organizer, one next step
  - **a top pick**
- **Then:** filter the results without searching again (type, distance, fee, status), and hand any event to outreach with one click.

### Size up competitors
- **In:** the profile; optionally the item and price to compare ("cupcakes, $5 each").
- **Work:** finds real nearby independents through local lists, reviews and forums. If the owner asks, it also reads each competitor's own menu or pricing page, explores their site, runs deeper market research, or saves prices to compare next time.
- **Out:**
  - **competitors:** up to 5, each with what they sell, their price, what customers praise and what they complain about
  - **price check:** the competitors' price range, where the owner's price sits, and a note on what that means
  - **gaps:** up to 3 the owner could fill, each with evidence
  - **channels:** where local customers look
  - **pitch:** one line built on the strongest gap
  - **next step:** one thing to do this week
  - **price changes:** what moved since the last check, if price watch is on

### Draft outreach
- **In:** a chosen event or contact, which often comes straight from Find events; any gaps found on competitors.
- **Work:** researches the organizer like a good sales rep would: dates, fees, which vendor categories are still open, the refund policy, and a published contact.
- **Out:**
  - **where to send it:** the organizer's published email or application form
  - **subject line:** names the event and the ask
  - **the email:** 50 to 100 words, one hook, one ask, [brackets] for things only the owner knows
  - **a follow-up DM:** only if the organizer takes them
  - **tips:** conflicting details to ask about, money rules to check before paying, and a sign-up line for customers at the stall
  - **sources**

## The moments that matter

1. **First minute:** paste a link or type two fields, and they're ready. No sign-up wall.
2. **Waiting:** runs take 1 to 4 minutes. Show live progress the owner can understand, and offer a way to stop.
3. **The answer:** the headline first (verdict, top pick, where your price sits), then the details below it.
4. **Trust check:** any fact can be traced to its source in one tap.
5. **Handoffs:** event to outreach, idea test to business plan, competitor gaps into the outreach angle. These should feel like one journey, not separate tools.
6. **Coming back:** price watch and saved results reward a return visit.

## Out of scope

- Sending email, DMs or texts
- Collecting customers' personal contact details
- Financial projections that aren't based on real numbers
- Accounts, payments and multi-user features, for now

## Notes for the rearchitecture

These describe what the code does today, to guide the split into modules:

- **One pattern runs all four jobs:** a question built from the profile goes to a Claude tool loop with web tools, which returns a structured, typed report. After that, code checks the report against the sources: it fixes or removes links Claude didn't see and drops claims that have no support. This shared shape should become one engine, with each job as a small config: prompt, tools, report schema and its checks.
- **Shared services:** web search (Tavily Search, with options for depth and specific sites), page reading (Extract), site exploration (Map and Crawl), deep research (Research, which is polled), a result cache, and a progress-event stream for the UI.
- **Duplication to remove:** the jobs each wrap search, caching and progress events slightly differently. The rules on facts versus advice and on sources are repeated across prompts. The rules on links and prices are checked in more than one place.
- **The API a new UI needs:**
  - read the business from a link
  - start a job and stream its progress
  - cancel a run
  - fetch the result
  - write the business plan
  - ask a follow-up question
  - hand an event off to outreach
  - read and save the price watch

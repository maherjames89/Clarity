// Types for the Clarity API (clarity/api.py). Report shapes mirror the pydantic models in clarity/jobs/*.py.
// When a backend model changes, change it here too.

// ---------- Requests ----------

/** The owner's profile, shared by every job (clarity/jobs/base.py Business). */
export interface Business {
  name: string // "Ballard Cupcake Co., a cupcake shop", or the idea
  area: string // "Ballard, Seattle"
  details?: string // in their own words: what they sell, prices, goals
  stage?: 'running' | 'idea'
  link?: string // website or Google Maps link
}

export type JobName = 'feasibility' | 'events' | 'competitors' | 'outreach'

export interface JobInput {
  business: Business
  extra?: string // what the owner typed in the job's own box
  options?: Record<string, boolean> // the job's switches, by key
  earlier?: Partial<Record<JobName, unknown>> // other jobs' reports, e.g. { competitors: report } for outreach
}

/** GET /api/jobs: how to draw each job's form. */
export interface JobInfo {
  name: JobName
  title: string
  button: string
  input_label: string | null
  options: { key: string; label: string; default: boolean; help: string }[]
}

// ---------- Stream events (clarity/agent.py) ----------

export interface PageResult {
  title: string
  url: string
  snippet: string
}

/** One finished tool call: a search, a page read, social posts... */
export interface Search {
  query: string // the label, e.g. "Ballard winter markets  [instagram.com]" or "Read page: https://..."
  cached: boolean
  results: PageResult[]
}

export interface Usage {
  input_tokens: number
  output_tokens: number
}

/** Progress events, one JSON line each, before the final result. */
export type ProgressEvent =
  | { type: 'text'; data: string } // the reply written so far
  | { type: 'note'; data: string } // a finished reply that leads to tool calls (one per round of searches)
  | { type: 'search_start'; data: string } // label of a tool call that just started
  | { type: 'search_done'; data: Search }
  | { type: 'usage'; data: Usage }
  | { type: 'report'; data: Record<string, unknown> } // the structured results, before the job's last checks
  | { type: 'round'; data: { n: number; max: number } } // a request to Claude starts; n > max means handing in results

export type StreamLine<R> = ProgressEvent | { type: 'result'; data: R } | { type: 'error'; data: string }

// ---------- Results ----------

/** POST /api/jobs/{name} result. */
export interface JobResult<Report> {
  answer: string
  report: Report | null // null when Claude didn't hand in results
  searches: Search[]
  usage: Usage
  pages_read?: number // different pages the tools returned
}

// ---------- Events (clarity/jobs/events.py) ----------

export type EventType =
  | 'Market or fair'
  | 'Festival'
  | 'Holiday event'
  | 'Pop-up'
  | 'Community or school'
  | 'Business or networking'
  | 'Other'
export type ApplicationStatus = 'Open' | 'Waitlist' | 'Closed' | 'Not published' | 'Requires confirmation'
export type Distance = 'In the neighborhood' | 'Nearby neighborhood' | 'Farther away'

export interface Preferences {
  summary: string
  must_have: string[]
  nice_to_have: string[]
}

export interface PreferenceCheck {
  preference: string
  status: 'Confirmed' | 'Not confirmed' | 'Does not meet'
  evidence: string
}

/** AI-generated suggestions: always render inside a Suggestion panel or label. */
export interface EventAdvice {
  why_picked: string
  audience_tags: string[]
  budget_status: 'Within budget' | 'Over budget' | 'Requires confirmation'
  audience: string
  budget_fit: string
  pros: string[]
  cons: string[]
  score: number // 1-10; 0 means not given
  score_reason: string
  strategy: string
  questions_for_organizer: string[]
  next_action: string
}

/** Facts come from the page at `url`. Missing ones are "Not published". */
export interface ClarityEvent {
  name: string
  date: string
  place: string
  how_to_apply: string
  deadline: string
  fee: string
  url: string // the source of every fact on this event ("" if the grounding check dropped it)
  fee_url?: string // where the fee came from, when not url ("" = same as url)
  deadline_url?: string
  how_to_apply_url?: string
  start_date: string // YYYY-MM-DD or ""
  fee_amount: number | null
  application_status: ApplicationStatus
  event_type: EventType
  distance: Distance
  checks: PreferenceCheck[]
  eligibility: string
  attendance: string
  advice: EventAdvice
  photo?: string // https photo from the event page, or "" (added by the job's finish step)
}

export interface EventsReport {
  preferences: Preferences
  events: ClarityEvent[] // ranked, best first
  top_pick: string // AI-generated
}

// ---------- Outreach (clarity/jobs/outreach.py) ----------

export interface OutreachTip {
  kind: 'conflict' | 'missing' | 'stall' | 'check' // sources disagree / couldn't confirm / at the stall / check before paying
  text: string
  url: string // "" when no single page
}

export interface OutreachReport {
  send_to: string // application form, email or contact page, or "not found"
  send_to_url?: string // the page that shows send_to, or ""
  angle?: string // why this pitch fits this event: a judgment, not a fact
  tip_items?: OutreachTip[] // typed tips; `tips` holds the same texts
  subject: string
  message: string // 50-100 words, [brackets] for what only the owner knows
  follow_up_dm: string // or "not needed"
  tips: string[] // conflicts and unconfirmed details first, then things to check before paying
  sources: string[] // URLs
}

// ---------- Competitors (clarity/jobs/competitors.py) ----------

export interface Competitor {
  name: string
  sells: string
  price: string // or "not found"
  praise: string
  complaints: string
  url: string
  price_url?: string // the page with the price, when not url
  reviews_url?: string // the page with praise and complaints, when not url
  distance?: string // only if a source gives it, else "not found"
}

export interface ItemPrice {
  competitor: string // matches Competitor.name
  price: string // "$4.75 each", or "not found"
  match: 'same' | 'closest' | 'not_on_menu' | 'not_published'
  matched_item: string // what they sell instead, when match is "closest"
  url: string // the page showing this price
}

export interface CompetitorItem {
  name: string // "Vanilla cupcake"
  unit: string // "each", "box of 6"
  owner_price: string // or "not given"
  prices: ItemPrice[]
  position: string // "below" | "in line" | "above" | "unknown"
}

export interface CompetitorsReport {
  summary: string
  compared_item: string
  competitors: Competitor[]
  price_check: { price_range: string; owner_price: string; position: string; note: string }
  items?: CompetitorItem[] // up to 4 of the owner's items, each compared across competitors
  gaps: { gap: string; evidence: string; move: string; url: string }[]
  channels: { channel: string; why: string; url: string }[]
  pitch: string
  overview: string
  overview_sources: string[]
  next_step: string
  watch?: unknown // only when the "watch" option is on; see clarity/watch.py
}

// ---------- Test an idea (clarity/jobs/feasibility.py) ----------

export interface FeasibilityReport {
  verdict: 'Promising' | 'Possible with changes' | 'Risky'
  headline: string
  verdict_reason: string
  factors: {
    factor: 'Demand' | 'Competition' | 'Startup costs' | 'Rules and permits' | 'Pricing'
    rating: number // 1-5
    finding: string
    url: string
  }[]
  your_price: number | null
  price_unit: string
  local_prices: { seller: string; price: number; url: string }[]
  costs: { item: string; estimate: string; url: string; frequency?: string }[] // frequency: "one-time", "monthly"... or "not found"
  risks: string[]
  risk_urls?: string[] // same order as risks; "" when a risk has no single source
  next_steps: string[]
  unknowns: string[]
}

export interface ReportByJob {
  events: EventsReport
  outreach: OutreachReport
  competitors: CompetitorsReport
  feasibility: FeasibilityReport
}

// ---------- Other endpoints ----------

/** POST /api/profile result. Fields may be "not found". */
export interface ProfileFound {
  name: string
  kind: string
  area: string
  summary: string
  website: string
}

export interface ProfileResult {
  profile: ProfileFound | null
  searches: Search[]
}

export interface PlanResult {
  plan: string // markdown
}

export interface ChatTurn {
  role: 'user' | 'assistant'
  content: string
}

export interface ChatResult {
  answer: string // markdown
  searches: Search[]
}

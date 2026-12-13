// Events result (Events.dc.html): must-haves, filters (no new search), the top pick with facts / checks /
// suggestion, and the other events. Every event's Draft email opens the email popup (EmailDraft).
// Facts carry a source chip to the event's own page (event.url); missing facts show as NotFound.
import { useState } from 'react'
import { Link } from 'react-router'
import type { ClarityEvent, EventsReport } from '../../api/types'
import { Page, PageHeader } from '../../components/AppShell'
import { Fact, NotFound, SourceChip, SourceLine } from '../../components/Facts'
import { isMissing, SourceIndex } from '../../lib/sources'
import { MailIcon } from '../../components/Icons'
import { FactLegend, ScoreBadge, Suggestion } from '../../components/Suggestion'
import { CheckChip } from '../../components/Tag'
import { paths } from '../../routes'
import type { SavedResult } from '../../state/saved'
import { EmailDraft } from './EmailDraft'
import { MarketIllustration } from './MarketIllustration'

const FILTERS: { key: string; label: string; test: (e: ClarityEvent) => boolean }[] = [
  { key: 'all', label: 'All', test: () => true },
  { key: 'open', label: 'Open to apply', test: (e) => e.application_status === 'Open' },
  { key: 'cheap', label: 'Under $75', test: (e) => e.fee_amount != null && e.fee_amount < 75 },
  // The backend gives distance as a category, not miles (see README gaps).
  { key: 'near', label: 'Nearby', test: (e) => e.distance !== 'Farther away' },
  { key: 'markets', label: 'Markets only', test: (e) => e.event_type === 'Market or fair' },
]
const FIRST_OTHERS = 3

function plural(n: number, word: string) {
  return `${n} ${word}${n === 1 ? '' : 's'}`
}

export function EventsResult({ result }: { result: SavedResult<'events'> }) {
  const report: EventsReport = result.report
  const [filter, setFilter] = useState('all')
  const [showAll, setShowAll] = useState(false)
  const [drafting, setDrafting] = useState<ClarityEvent | null>(null)

  const events = report.events ?? []
  const shown = events.filter(FILTERS.find((f) => f.key === filter)!.test)
  const [top, ...others] = shown
  const visibleOthers = showAll ? others : others.slice(0, FIRST_OTHERS)
  const must = report.preferences?.must_have ?? []
  const title = result.extra.trim()
    ? `${plural(events.length, 'upcoming event')}`
    : `${plural(events.length, 'event')} in the next 90 days`

  return (
    <Page>
      <PageHeader
        title={title}
        lede={
          <>
            {must.length ? must.join(' · ') : 'No must-haves given'} ·{' '}
            <Link to={`${paths.events}?change=${result.id}`}>change what matters</Link>
          </>
        }
        aside={<FactLegend />}
      />

      {events.length === 0 ? (
        <div className="card card--pad" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <h2 className="h2">No events with a confirmed date</h2>
          <p className="lede">
            Clarity only lists events whose date a source confirms, and none came up this time. Nothing was invented. Try
            fewer must-haves or a wider area.
          </p>
          <Link to={`${paths.events}?change=${result.id}`} className="btn btn--primary" style={{ alignSelf: 'flex-start' }}>
            Change what matters
          </Link>
        </div>
      ) : (
        <>
          <div className="pills" role="group" aria-label="Filter results">
            {FILTERS.map((f) => (
              <button
                key={f.key}
                type="button"
                className="pill"
                aria-pressed={filter === f.key}
                onClick={() => {
                  setFilter(f.key)
                  setShowAll(false)
                }}
              >
                {f.key === 'all' ? `All ${events.length}` : f.label}
              </button>
            ))}
            <span className="small" style={{ marginLeft: 'auto' }}>
              Filters don't search again
            </span>
          </div>

          {!top ? (
            <p className="lede" role="status">
              None of your {plural(events.length, 'event')} match this filter.{' '}
              <button type="button" className="btn btn--quiet" onClick={() => setFilter('all')}>
                Show all
              </button>
            </p>
          ) : (
            <TopPick key={top.url + top.name} event={top} isTop={top === events[0]} onDraft={() => setDrafting(top)} />
          )}

          {others.length > 0 && (
            <section style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <h2 className="eyebrow">Also worth a look</h2>
              <div className="grid-cards">
                {visibleOthers.map((event) => (
                  <EventCard key={event.url + event.name} event={event} onDraft={() => setDrafting(event)} />
                ))}
              </div>
              {!showAll && others.length > FIRST_OTHERS && (
                <button type="button" className="btn btn--quiet" style={{ alignSelf: 'flex-start' }} onClick={() => setShowAll(true)}>
                  Show {others.length - FIRST_OTHERS} more
                </button>
              )}
            </section>
          )}
        </>
      )}

      {drafting && <EmailDraft event={drafting} from={result} onClose={() => setDrafting(null)} />}
    </Page>
  )
}

function StatusFact({ event, sources }: { event: ClarityEvent; sources: SourceIndex }) {
  const s = event.application_status
  if (s === 'Requires confirmation') return <span className="warn">Not confirmed: ask the organizer</span>
  const text = { Open: 'Applications open', Waitlist: 'Waitlist only', Closed: 'Applications closed', 'Not published': '' }[s]
  return (
    <Fact value={text} url={event.url} sources={sources}>
      <span className={s === 'Open' ? 'ok' : undefined} style={{ fontWeight: 600 }}>
        {text}
      </span>
    </Fact>
  )
}

function ApplyFact({ event, sources }: { event: ClarityEvent; sources: SourceIndex }) {
  const value = event.how_to_apply
  const isLink = /^https?:\/\//.test(value.trim())
  return (
    <Fact value={value} url={event.url} sources={sources}>
      {isLink ? (
        <a href={value.trim()} target="_blank" rel="noopener noreferrer">
          Application page
        </a>
      ) : (
        value
      )}
    </Fact>
  )
}

function TopPick({ event, isTop, onDraft }: { event: ClarityEvent; isTop: boolean; onDraft: () => void }) {
  const sources = new SourceIndex()
  sources.number(event.url) // register before rendering the Sources line
  const advice = event.advice
  const why = advice.why_picked
  const questions = advice.questions_for_organizer.slice(0, 2)
  const [photoFailed, setPhotoFailed] = useState(false)
  const photo = photoFailed ? '' : event.photo

  return (
    <article className="top-pick" aria-labelledby="top-pick-name">
      <div className="top-pick__media">
        {photo ? (
          <img src={photo} alt={`Photo from the ${event.name} page`} onError={() => setPhotoFailed(true)} />
        ) : (
          <MarketIllustration />
        )}
        <span className="top-pick__badge">
          {isTop ? 'Top pick' : 'Best match'}
          {advice.score ? ` · fit ${advice.score}/10` : ''}
        </span>
        <span className={photo ? 'top-pick__caption top-pick__caption--photo' : 'top-pick__caption'}>
          {photo ? (
            <>
              Photo from the event page
              <SourceChip url={event.url} n={sources.number(event.url)} />
            </>
          ) : (
            'Illustration · no photo on the event page'
          )}
        </span>
      </div>

      <div className="top-pick__facts">
        <h2 id="top-pick-name" className="h2">
          {event.name}
        </h2>
        <dl className="facts">
          <dt>Date</dt>
          <dd>
            <Fact value={event.date} url={event.url} sources={sources} missing="Not found" />
          </dd>
          <dt>Place</dt>
          <dd>
            <Fact value={event.place} url={event.url} sources={sources} missing="Not found" />
          </dd>
          <dt>Fee</dt>
          <dd>
            <Fact value={event.fee} url={event.url} sources={sources} />
          </dd>
          <dt>Apply by</dt>
          <dd style={{ fontWeight: isMissing(event.deadline) ? undefined : 600 }}>
            <Fact value={event.deadline} url={event.url} sources={sources} />
          </dd>
          <dt>How</dt>
          <dd>
            <ApplyFact event={event} sources={sources} />
          </dd>
          <dt>Status</dt>
          <dd>
            <StatusFact event={event} sources={sources} />
          </dd>
        </dl>
        {event.checks.length > 0 && (
          <ul className="checks" aria-label="Your must-haves, checked against the sources">
            {event.checks.map((check) => (
              <CheckChip key={check.preference} check={check} />
            ))}
          </ul>
        )}
        <SourceLine items={sources.list()} />
      </div>

      <Suggestion className="top-pick__suggest">
        {why ? <p>{why}</p> : null}
        {(advice.pros.length > 0 || advice.cons.length > 0) && (
          <div className="pros-cons">
            <div>
              <b>Pros</b>
              <ul>
                {advice.pros.map((pro) => (
                  <li key={pro}>{pro}</li>
                ))}
              </ul>
            </div>
            <div>
              <b>Cons</b>
              <ul>
                {advice.cons.map((con) => (
                  <li key={con}>{con}</li>
                ))}
              </ul>
            </div>
          </div>
        )}
        {questions.length > 0 && (
          <p>
            <b>Ask the organizer:</b> {questions.join(' ')}
          </p>
        )}
        {advice.next_action && (
          <p>
            <b>Next step:</b> {advice.next_action}
          </p>
        )}
        <button type="button" className="btn btn--primary btn--block" style={{ marginTop: 'auto', minHeight: 48 }} onClick={onDraft}>
          <MailIcon />
          Draft an email to the organizer
        </button>
      </Suggestion>
    </article>
  )
}

/** One line on how the event did against the owner's must-haves. */
function checkSummary(event: ClarityEvent) {
  const fails = event.checks.filter((c) => c.status === 'Does not meet')
  const unsure = event.checks.filter((c) => c.status === 'Not confirmed')
  if (fails.length) return <span className="event-card__status warn">Does not meet: {fails.map((c) => c.preference).join(', ')}</span>
  if (unsure.length)
    return (
      <span className="event-card__status warn">
        {unsure.map((c) => c.preference).join(', ')} not confirmed
      </span>
    )
  if (event.checks.length) return <span className="event-card__status ok">All must-haves confirmed</span>
  return null
}

function EventCard({ event, onDraft }: { event: ClarityEvent; onDraft: () => void }) {
  const sources = new SourceIndex()
  const n = sources.number(event.url)
  const status = { Open: 'Open', Waitlist: 'Waitlist only', Closed: 'Closed' }[event.application_status as string]
  return (
    <article className="card card--hover event-card">
      <span className="event-card__head">
        <h3 className="event-card__name">{event.name}</h3>
        <ScoreBadge score={event.advice.score} low={7} />
      </span>
      <span className="event-card__meta">
        {isMissing(event.date) ? <NotFound>date not found</NotFound> : event.date} ·{' '}
        {isMissing(event.fee) ? <NotFound>fee not published</NotFound> : event.fee} ·{' '}
        {isMissing(event.deadline) ? <NotFound>deadline not published</NotFound> : `apply by ${event.deadline}`}
        {status && ` · ${status}`}
        <SourceChip url={event.url} n={n} />
      </span>
      {checkSummary(event)}
      <button type="button" className="btn btn--outline" style={{ alignSelf: 'flex-start', marginTop: 2, fontSize: 13 }} onClick={onDraft}>
        Draft email
      </button>
    </article>
  )
}

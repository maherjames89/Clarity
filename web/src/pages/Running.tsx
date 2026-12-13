// Live run (Running.dc.html): plain-language steps from the stream, pages read so far, and Stop.
// Stopping closes the connection, which cancels the run on the server; nothing is saved.
// Built for events; other jobs get their own copy in RUN_COPY and reuse the rest.
import { useEffect } from 'react'
import { Link, Navigate, useNavigate, useParams } from 'react-router'
import type { JobName } from '../api/types'
import { Page, PageHeader } from '../components/AppShell'
import { CheckIcon } from '../components/Icons'
import { paths, resultPath } from '../routes'
import { shortUrl, type Progress } from '../state/progress'
import { startRun, stopRun, useRun } from '../state/run'
import { findResult, useSaved } from '../state/saved'

interface RunCopy {
  title: string
  steps: [understood: string, read: (n: number) => string, checking: string, ranking: string]
  searchingFor: string // "events near you": the third step reads "Searching for ..." then "Searched for ..."
  startPath: string // where "Start again" with new input lives
}

const RUN_COPY: Partial<Record<JobName, RunCopy>> = {
  events: {
    title: 'Looking for markets that suit you',
    steps: [
      'Understood what you need',
      (n) => (n ? `Read ${n} event and organizer pages` : 'Reading event and organizer pages'),
      'Checking fees, deadlines and how to apply',
      'Ranking by how well each one fits',
    ],
    searchingFor: 'events near you',
    startPath: paths.events,
  },
  competitors: {
    title: 'Sizing up your competitors',
    steps: [
      'Understood what you sell',
      (n) => (n ? `Read ${n} competitor and review pages` : 'Reading competitor and review pages'),
      'Checking prices, reviews and what is missing nearby',
      'Putting the price check together',
    ],
    searchingFor: 'competitors near you',
    startPath: paths.competitors,
  },
  feasibility: {
    title: 'Testing your idea',
    steps: [
      'Understood your idea',
      (n) => (n ? `Read ${n} pages on costs, rules and local prices` : 'Reading pages on costs, rules and local prices'),
      'Checking what locals say and what it would cost',
      'Rating the five factors',
    ],
    searchingFor: 'demand, costs and rules',
    startPath: paths.idea,
  },
}

const GENERIC: RunCopy = {
  title: 'Working on it',
  steps: ['Understood what you need', (n) => (n ? `Read ${n} pages` : 'Reading pages'), 'Checking the details', 'Putting your results together'],
  searchingFor: 'what you asked about',
  startPath: paths.home,
}

type StepState = 'done' | 'active' | 'todo'

/** Which step is active, from the stream: no search yet, first round, later rounds, results in. */
function activeStep(p: Progress): number {
  if (p.reportReady) return 3
  if (p.rounds >= 2) return 2
  if (p.lastLabel) return 1
  return 0
}

function percent(p: Progress): number {
  if (p.reportReady) return 92
  return Math.min(85, 8 + p.rounds * 15 + (p.searching.length ? 6 : 0))
}

function Step({ state, children, sub }: { state: StepState; children: React.ReactNode; sub?: React.ReactNode }) {
  return (
    <li className={`step step--${state}`}>
      <span className="step__icon">{state === 'done' && <span style={{ color: '#fff', display: 'flex' }}><CheckIcon /></span>}</span>
      <span className="step__body">
        <span>
          {children}
          {state !== 'todo' && <span className="visually-hidden">{state === 'done' ? ' (done)' : ' (in progress)'}</span>}
        </span>
        {sub}
      </span>
    </li>
  )
}

export function Running() {
  const { job = '' } = useParams()
  const run = useRun()
  const saved = useSaved()
  const navigate = useNavigate()
  const copy = RUN_COPY[job as JobName] ?? GENERIC

  useEffect(() => {
    if (run?.job === job && run.status === 'done' && run.resultId) {
      navigate(resultPath[run.job](run.resultId), { replace: true })
    }
  }, [run, job, navigate])

  if (!run || run.job !== job) {
    return <Navigate to={copy.startPath} replace />
  }

  const earlier = findResult(saved, run.job)
  const restart = () => void startRun(run.job, run.input)

  if (run.status === 'stopped') {
    return (
      <Page>
        <div className="center-card" role="status">
          <h1 className="h1" style={{ fontSize: 28 }}>
            Search stopped
          </h1>
          <p className="lede" style={{ lineHeight: 1.5 }}>
            Nothing was saved. Your profile and earlier results are unchanged.
          </p>
          <button type="button" className="btn btn--primary btn--lg" style={{ marginTop: 8 }} onClick={restart}>
            Start again
          </button>
          {earlier && (
            <Link to={resultPath[run.job](earlier.id)} style={{ fontSize: 14, padding: 10 }}>
              See your last results
            </Link>
          )}
        </div>
      </Page>
    )
  }

  if (run.status === 'failed' || (run.status === 'done' && !run.resultId)) {
    return (
      <Page>
        <div className="center-card" role="alert">
          <h1 className="h1" style={{ fontSize: 28 }}>
            {run.status === 'failed' ? "The search didn't finish" : 'No results to show'}
          </h1>
          <p className="lede" style={{ lineHeight: 1.5, whiteSpace: 'pre-wrap' }}>
            {run.error ?? run.noReport}
          </p>
          <p className="small">Nothing was saved.</p>
          <button type="button" className="btn btn--primary btn--lg" onClick={restart}>
            Try again
          </button>
          <Link to={copy.startPath} style={{ fontSize: 14, padding: 10 }}>
            Change what you asked for
          </Link>
        </div>
      </Page>
    )
  }

  const p = run.progress
  const active = activeStep(p)
  const state = (i: number): StepState => (i < active ? 'done' : i === active ? 'active' : 'todo')
  const searchingNow = p.searching.length ? `Searching: ${p.lastLabel}` : 'Reading what came back'
  const recent = p.pages.slice(-6).reverse()

  return (
    <Page gap={28}>
      <PageHeader
        title={copy.title}
        lede="Usually 1 to 4 minutes. You can leave this page; we'll keep going."
        aside={
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4, alignItems: 'flex-end' }}>
            <button type="button" className="btn btn--outline" style={{ background: 'transparent' }} onClick={stopRun}>
              Stop search
            </button>
            <span className="small">Stopping saves nothing half-finished</span>
          </div>
        }
      />

      <div
        className="progress"
        role="progressbar"
        aria-label="Search progress (estimate)"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={percent(p)}
      >
        <div className="progress__bar" style={{ width: `${percent(p)}%` }} />
      </div>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 24, alignItems: 'flex-start' }}>
        <section className="card card--pad" style={{ flex: '3 1 380px', display: 'flex', flexDirection: 'column', gap: 16 }}>
          <h2 className="eyebrow">What's happening</h2>
          <ol className="steps" aria-live="polite">
            <Step
              state={state(0)}
              sub={
                run.input.extra?.trim() ? (
                  <span className="small" style={{ fontSize: 13 }}>
                    Your words: "{run.input.extra.trim()}"
                  </span>
                ) : undefined
              }
            >
              {active === 0 ? 'Reading what you asked for' : copy.steps[0]}
            </Step>
            <Step state={p.pages.length ? 'done' : 'todo'}>{copy.steps[1](p.pages.length)}</Step>
            <Step state={active === 1 ? 'active' : active > 1 ? 'done' : 'todo'}>
              {active === 1 ? searchingNow : active > 1 ? `Searched for ${copy.searchingFor}` : `Searching for ${copy.searchingFor}`}
            </Step>
            <Step
              state={state(2)}
              sub={active === 2 ? <span className="small" style={{ fontSize: 13 }}>{searchingNow}</span> : undefined}
            >
              {copy.steps[2]}
            </Step>
            <Step state={state(3)}>{copy.steps[3]}</Step>
          </ol>
        </section>

        <section style={{ flex: '2 1 300px', display: 'flex', flexDirection: 'column', gap: 12, minWidth: 0 }}>
          <h2 className="eyebrow">Pages read so far · {p.pages.length}</h2>
          {recent.length > 0 && (
            <div className="list-card">
              {recent.map((page) => (
                <div key={page.url} className="list-card__row">
                  <a
                    href={page.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{ fontWeight: 500, color: 'var(--ink)', textDecoration: 'none', minWidth: 0, overflowWrap: 'anywhere' }}
                  >
                    {page.title || shortUrl(page.url)}
                  </a>
                  <span style={{ color: 'var(--muted)', flex: 'none' }}>{shortUrl(page.url).split('/')[0]}</span>
                </div>
              ))}
            </div>
          )}
          <p style={{ fontSize: 13, lineHeight: 1.5, color: 'var(--muted)' }}>
            These are pages being read, not results yet. Only what a page states makes it into your results, with a link
            to it.
          </p>
        </section>
      </div>
    </Page>
  )
}

import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import { Cancelled, writePlan } from '../../api/client'
import { Page, PageHeader } from '../../components/AppShell'
import { SourceLine } from '../../components/Facts'
import { clip, shortDate } from '../../lib/format'
import { Markdown } from '../../lib/markdown'
import { SourceIndex } from '../../lib/sources'
import { paths } from '../../routes'
import { savePlan, usePlans } from '../../state/plans'
import { emptyProgress, nextProgress, type Progress } from '../../state/progress'
import type { SavedResult } from '../../state/saved'
import { FollowUp } from './FollowUp'
import { FillGaps } from './FillGaps'

/** Every URL in a text, in the order it is first used, so the Sources line matches the chips. */
function urlsIn(text: string): string[] {
  return [...text.matchAll(/https?:\/\/[^\s)<\]]+/g)].map((m) => m[0].replace(/[.,;]+$/, ''))
}

export function PlanView({ result }: { result: SavedResult<'feasibility'> }) {
  const plans = usePlans()
  const saved = plans[result.id]
  // Arriving from "Turn this into a business plan" is the request to write it, so a missing plan starts writing.
  const [writing, setWriting] = useState<Progress | null>(saved ? null : emptyProgress)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)
  const controller = useRef<AbortController | null>(null)

  /** Ask the API for the plan. Sets state only as results arrive; call begin() first to show "writing". */
  const run = useCallback(async () => {
    controller.current?.abort()
    const mine = new AbortController()
    controller.current = mine
    try {
      const { plan } = await writePlan(result.business, result.report, {
        signal: mine.signal,
        onEvent: (event) => setWriting((p) => nextProgress(p ?? emptyProgress, event)),
      })
      savePlan(result.id, plan)
    } catch (e) {
      if (e instanceof Cancelled) return
      setError(e instanceof Error ? e.message : 'Something went wrong. Try again.')
    } finally {
      if (controller.current === mine) setWriting(null)
    }
  }, [result])
  const begin = () => {
    setError('')
    setWriting(emptyProgress)
    void run()
  }

  useEffect(() => {
    // oxlint-disable-next-line react/set-state-in-effect -- starts a request; state is set only when it answers
    if (!plans[result.id]) void run()
    return () => controller.current?.abort()
    // Only on arrival: a plan that is already written is reused, and Stop must not restart it.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const stop = () => {
    controller.current?.abort()
    setWriting(null)
  }

  const header = (
    <PageHeader
      title="Your one-page plan"
      lede="Built only on numbers we found. Orange gaps are yours to fill."
      aside={
        saved && (
          <div className="head-actions no-print">
            <button
              type="button"
              className="btn btn--quiet"
              onClick={() => {
                void navigator.clipboard?.writeText(saved.plan).then(() => {
                  setCopied(true)
                  setTimeout(() => setCopied(false), 2000)
                })
              }}
            >
              {copied ? 'Copied' : 'Copy text'}
            </button>
            <button type="button" className="btn btn--primary" onClick={() => window.print()}>
              Print or save as PDF
            </button>
          </div>
        )
      }
    />
  )
  const back = (
    <Link to={paths.ideaResult(result.id)} className="back-chip no-print">
      ← From your idea test
    </Link>
  )

  if (!saved) {
    return (
      <Page>
        {back}
        {header}
        <div className="center-card" style={{ margin: '24px auto' }} role={error ? 'alert' : 'status'}>
          {writing ? (
            <>
              <h2 className="h2" style={{ fontSize: 24 }}>
                Writing your plan
              </h2>
              <p className="lede">
                {writing.lastLabel ? `Checking: ${writing.lastLabel}` : 'Using the numbers from your idea test.'} Usually under a minute.
              </p>
              <button type="button" className="btn btn--outline" onClick={stop}>
                Stop
              </button>
            </>
          ) : (
            <>
              <h2 className="h2" style={{ fontSize: 24 }}>
                {error ? "The plan didn't finish" : 'Plan not written'}
              </h2>
              {error && <p className="lede">{error}</p>}
              <p className="small">Nothing was saved.</p>
              <button type="button" className="btn btn--primary btn--lg" onClick={begin}>
                {error ? 'Try again' : 'Write my plan'}
              </button>
            </>
          )}
        </div>
      </Page>
    )
  }

  // The plan's own "# Title" line becomes the document's name, so it isn't shown twice.
  const titled = saved.plan.match(/^\s*#\s+(.+)\n/)
  const body = titled ? saved.plan.slice(titled[0].length) : saved.plan
  const sources = new SourceIndex()
  urlsIn(body).forEach((u) => sources.number(u))

  return (
    <Page>
      {back}
      {header}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 24, alignItems: 'flex-start' }}>
        <article className="doc" aria-label="Business plan">
          <div className="doc__head">
            <span className="doc__name">{clip(titled ? titled[1] : result.business.name, 90)}</span>
            <span className="small" style={{ fontSize: 13 }}>
              Business plan · {result.business.area} · {shortDate(saved.createdAt)}
            </span>
          </div>
          <Markdown text={body} sources={sources} />
          <SourceLine items={sources.list()} />
        </article>

        <aside className="plan-aside no-print">
          <FillGaps plan={saved.plan} onUpdate={(text) => savePlan(result.id, text, saved.createdAt)} />
          <FollowUp result={result} plan={saved.plan} />
        </aside>
      </div>
    </Page>
  )
}

// The email popup (EventsEmail.dc.html), opened from any event's Draft email button. It hands the event to the
// outreach job, streams its progress, and shows the draft with Copy / Open buttons only: Clarity never sends.
// A finished draft is saved per event, so reopening shows it again without a new run.
import { useEffect, useRef, useState } from 'react'
import { Cancelled, runJob } from '../../api/client'
import type { ClarityEvent, OutreachReport } from '../../api/types'
import { NotFound, SourceChip, SourceLine, WithPlaceholders } from '../../components/Facts'
import { isMissing, SourceIndex } from '../../lib/sources'
import { tipKind } from '../../lib/tips'
import { CheckIcon } from '../../components/Icons'
import { Modal } from '../../components/Modal'
import { Suggestion } from '../../components/Suggestion'
import { Tag } from '../../components/Tag'
import { emptyProgress, nextProgress, type Progress } from '../../state/progress'
import { findResult, saveResult, savedStore, useSaved, type SavedResult } from '../../state/saved'

/** The outreach job's "which event" text, as the Streamlit app wrote it. */
function outreachRequest(event: ClarityEvent) {
  return (
    `The organizer of ${event.name} (${event.date}, ${event.place}), asking for a vendor spot. ` +
    `Event page: ${event.url}`
  )
}

type State =
  | { status: 'running'; progress: Progress }
  | { status: 'failed'; error: string }
  | { status: 'stopped' }
  | { status: 'done'; draft: SavedResult<'outreach'> }

export function EmailDraft({ event, from, onClose }: { event: ClarityEvent; from: SavedResult<'events'>; onClose: () => void }) {
  const saved = useSaved()
  const existing = saved.find(
    (r): r is SavedResult<'outreach'> =>
      r.job === 'outreach' && r.about?.resultId === from.id && r.about.eventUrl === event.url,
  )
  const [state, setState] = useState<State>(existing ? { status: 'done', draft: existing } : { status: 'running', progress: emptyProgress })
  const controller = useRef<AbortController | null>(null)

  const run = () => {
    controller.current?.abort()
    const mine = new AbortController()
    controller.current = mine
    const competitors = findResult(savedStore.get(), 'competitors')?.report
    runJob(
      'outreach',
      { business: from.business, extra: outreachRequest(event), earlier: competitors ? { competitors } : {} },
      {
        signal: mine.signal,
        onEvent: (e) => setState((s) => (s.status === 'running' ? { ...s, progress: nextProgress(s.progress, e) } : s)),
      },
    )
      .then((result) => {
        if (!result.report) throw new Error(result.answer || 'No draft came back. Try again.')
        const draft = saveResult({
          job: 'outreach',
          business: from.business,
          extra: outreachRequest(event),
          answer: result.answer,
          report: result.report,
          about: { resultId: from.id, eventUrl: event.url, eventName: event.name },
        })
        if (controller.current === mine) setState({ status: 'done', draft })
      })
      .catch((error) => {
        if (controller.current !== mine) return
        if (error instanceof Cancelled) setState({ status: 'stopped' })
        else setState({ status: 'failed', error: error instanceof Error ? error.message : String(error) })
      })
  }

  const start = () => {
    setState({ status: 'running', progress: emptyProgress })
    run()
  }

  useEffect(() => {
    if (!existing) run()
    return () => controller.current?.abort() // closing the popup stops the run
    // eslint-disable-next-line react-hooks/exhaustive-deps -- start once per opened event
  }, [])

  return (
    <Modal
      eyebrow={`${event.name} · ${event.date}`}
      title="Your first email, ready to edit"
      subtitle="Clarity never sends anything. Fill in the orange bits, then send it yourself."
      onClose={onClose}
    >
      {state.status === 'running' && (
        <div className="card card--pad" role="status" aria-live="polite" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <p style={{ fontWeight: 600 }}>Writing your email…</p>
          <p className="small" style={{ fontSize: 13, overflowWrap: 'anywhere' }}>
            {state.progress.lastLabel
              ? `Checking the organizer's pages: ${state.progress.lastLabel}`
              : 'Reading the event page and the organizer’s recent posts'}
            {state.progress.pages.length > 0 && ` · ${state.progress.pages.length} pages read`}
          </p>
          <button type="button" className="btn btn--outline" style={{ alignSelf: 'flex-start' }} onClick={() => controller.current?.abort()}>
            Stop
          </button>
        </div>
      )}
      {state.status === 'stopped' && (
        <Retry title="Stopped. Nothing was saved." onRetry={start} />
      )}
      {state.status === 'failed' && <Retry title="The draft didn't finish." detail={state.error} onRetry={start} />}
      {state.status === 'done' && <Draft report={state.draft.report} onRedo={start} />}
    </Modal>
  )
}

function Retry({ title, detail, onRetry }: { title: string; detail?: string; onRetry: () => void }) {
  return (
    <div className="card card--pad" role="alert" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      <p style={{ fontWeight: 600 }}>{title}</p>
      {detail && <p className="lede">{detail}</p>}
      <button type="button" className="btn btn--primary" style={{ alignSelf: 'flex-start' }} onClick={onRetry}>
        Draft it again
      </button>
    </div>
  )
}

const EMAIL = /[\w.+-]+@[\w-]+(\.[\w-]+)+/

function host(url: string) {
  try {
    return new URL(url).hostname.replace(/^www\./, '')
  } catch {
    return ''
  }
}

/** How to reach the organizer: an email, a form or page, or nothing published. */
function recipient(sendTo: string) {
  const text = sendTo.trim()
  const email = text.match(EMAIL)?.[0]
  const url = text.match(/https?:\/\/\S+/)?.[0]?.replace(/[).,]+$/, '')
  if (isMissing(text)) return { kind: 'none' as const }
  if (email) return { kind: 'email' as const, email, text }
  if (url) return { kind: 'url' as const, url, text }
  return { kind: 'text' as const, text }
}

function Draft({ report, onRedo }: { report: OutreachReport; onRedo: () => void }) {
  const [subject, setSubject] = useState(report.subject)
  const [message, setMessage] = useState(report.message)
  const [editing, setEditing] = useState(false)
  const [copied, setCopied] = useState(false)

  const sources = new SourceIndex()
  report.sources.forEach((url) => sources.number(url))
  const to = recipient(report.send_to)
  // The chip for "To": the source on the same site as the address, if there is one.
  const toHost = to.kind === 'email' ? to.email.split('@')[1] : to.kind === 'url' ? host(to.url) : ''
  const toSource = report.sources.find((url) => toHost && host(url).endsWith(toHost.replace(/^www\./, '')))
  const words = message.trim().split(/\s+/).filter(Boolean).length
  const mailto = `mailto:${to.kind === 'email' ? to.email : ''}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(message)}`
  const dm = report.follow_up_dm

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(`Subject: ${subject}\n\n${message}`)
      setCopied(true)
    } catch {
      setEditing(true) // clipboard blocked: show the text box so they can select and copy by hand
    }
  }

  return (
    <div className="draft-layout">
      <section className="draft" aria-label="Email draft">
        <div className="draft__row">
          <span className="draft__key">{to.kind === 'url' ? 'Apply at' : 'To'}</span>
          <span style={{ fontWeight: 500, minWidth: 0, overflowWrap: 'anywhere' }}>
            {to.kind === 'none' && <NotFound>Not found: no published email or form</NotFound>}
            {to.kind === 'email' && to.email}
            {to.kind === 'url' && (
              <a href={to.url} target="_blank" rel="noopener noreferrer">
                {to.text === to.url ? host(to.url) : to.text}
              </a>
            )}
            {to.kind === 'text' && to.text}
            {to.kind !== 'none' && <SourceChip url={toSource} n={sources.number(toSource)} />}
          </span>
        </div>
        <div className="draft__row" style={{ flexWrap: 'nowrap' }}>
          <label htmlFor="draft-subject" className="draft__key">
            Subject
          </label>
          <input
            id="draft-subject"
            className="draft__subject"
            value={subject}
            onChange={(e) => {
              setSubject(e.target.value)
              setCopied(false)
            }}
          />
        </div>
        {editing ? (
          <div style={{ padding: '12px 18px' }}>
            <label htmlFor="draft-body" className="visually-hidden">
              Email text
            </label>
            <textarea
              id="draft-body"
              className="textarea"
              rows={10}
              value={message}
              onChange={(e) => {
                setMessage(e.target.value)
                setCopied(false)
              }}
            />
          </div>
        ) : (
          <div className="draft__body">
            {message
              .split(/\n\s*\n/)
              .filter((para) => para.trim())
              .map((para, i) => (
                <p key={i}>
                  <WithPlaceholders text={para.trim()} />
                </p>
              ))}
          </div>
        )}
        <div className="draft__foot">
          <span className="small">{words} words · one hook, one ask</span>
          <button type="button" className="btn btn--quiet" onClick={() => setEditing(!editing)}>
            {editing ? 'Done editing' : 'Edit text'}
          </button>
          <span style={{ marginLeft: 'auto', display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            {to.kind === 'url' ? (
              <a className="btn btn--outline" href={to.url} target="_blank" rel="noopener noreferrer">
                Open the form
              </a>
            ) : (
              <a className="btn btn--outline" href={mailto}>
                Open in Mail
              </a>
            )}
            <button type="button" className="btn btn--primary" onClick={copy} aria-live="polite">
              {copied ? (
                <>
                  Copied <CheckIcon />
                </>
              ) : (
                'Copy email'
              )}
            </button>
          </span>
        </div>
      </section>

      <aside className="draft-side">
        {!isMissing(dm) && dm.trim().toLowerCase() !== 'not needed' && (
          <Suggestion label="Clarity suggests · a short message for Instagram or text">
            <span style={{ fontSize: 13 }}>
              <WithPlaceholders text={dm} />
            </span>
          </Suggestion>
        )}
        {report.tips.length > 0 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            <h3 className="eyebrow" style={{ fontSize: 12 }}>
              Before you pay anything
            </h3>
            <ul className="tips" style={{ margin: 0 }}>
              {report.tips.map((tip) => {
                const { kind, label } = tipKind(tip)
                return (
                  <li key={tip}>
                    <Tag kind={kind}>{label}</Tag>
                    <span>{tip}</span>
                  </li>
                )
              })}
            </ul>
          </div>
        )}
        {sources.list().length > 0 ? <SourceLine items={sources.list()} /> : <NotFound variant="box">No sources returned</NotFound>}
        <button type="button" className="btn btn--quiet" style={{ alignSelf: 'flex-start' }} onClick={onRedo}>
          Draft it again
        </button>
      </aside>
    </div>
  )
}

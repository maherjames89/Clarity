// Follow-up questions about the idea test and the plan (askFollowUp). Answers are markdown; links become chips.
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { askFollowUp, Cancelled } from '../../api/client'
import type { ChatTurn } from '../../api/types'
import { SourceLine } from '../../components/Facts'
import { TextField } from '../../components/Inputs'
import { Markdown } from '../../lib/markdown'
import { SourceIndex } from '../../lib/sources'
import { emptyProgress, nextProgress, type Progress } from '../../state/progress'
import type { SavedResult } from '../../state/saved'

const STARTERS = ['Which step should I do first?', "What's the cheapest way to start?"]

function Answer({ text }: { text: string }) {
  const sources = new SourceIndex()
  for (const m of text.matchAll(/https?:\/\/[^\s)<\]]+/g)) sources.number(m[0].replace(/[.,;]+$/, ''))
  return (
    <div className="chat__answer">
      <Markdown text={text} sources={sources} />
      <SourceLine items={sources.list()} />
    </div>
  )
}

export function FollowUp({ result, plan }: { result: SavedResult<'feasibility'>; plan: string }) {
  const [turns, setTurns] = useState<ChatTurn[]>([])
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState<Progress | null>(null)
  const [error, setError] = useState('')
  const controller = useRef<AbortController | null>(null)
  useEffect(() => () => controller.current?.abort(), [])

  const ask = async (text: string) => {
    const q = text.trim()
    if (!q || busy) return
    const mine = new AbortController()
    controller.current = mine
    setError('')
    setQuestion('')
    setTurns((t) => [...t, { role: 'user', content: q }])
    setBusy(emptyProgress)
    try {
      const { answer } = await askFollowUp(
        { business: result.business, report: result.report, question: q, history: turns, plan },
        { signal: mine.signal, onEvent: (event) => setBusy((p) => nextProgress(p ?? emptyProgress, event)) },
      )
      setTurns((t) => [...t, { role: 'assistant', content: answer }])
    } catch (e) {
      if (e instanceof Cancelled) return
      setError(e instanceof Error ? e.message : 'Something went wrong. Try again.')
    } finally {
      if (controller.current === mine) setBusy(null)
    }
  }

  const submit = (event: FormEvent) => {
    event.preventDefault()
    void ask(question)
  }

  return (
    <section className="card side-card" aria-label="Follow-up questions">
      <h2 className="h2" style={{ fontSize: 19 }}>
        Ask a follow-up
      </h2>
      {turns.length === 0 && (
        <div className="pills">
          {STARTERS.map((s) => (
            <button key={s} type="button" className="pill" disabled={!!busy} onClick={() => void ask(s)}>
              {s}
            </button>
          ))}
        </div>
      )}
      {turns.length > 0 && (
        <div className="chat" aria-live="polite">
          {turns.map((t, i) =>
            t.role === 'user' ? (
              <p key={i} className="chat__you">
                {t.content}
              </p>
            ) : (
              <Answer key={i} text={t.content} />
            ),
          )}
        </div>
      )}
      {busy && (
        <p className="small" role="status" style={{ fontSize: 13 }}>
          {busy.lastLabel ? `Looking up: ${busy.lastLabel}` : 'Thinking it through'}...{' '}
          <button type="button" className="link-btn" onClick={() => controller.current?.abort()}>
            Stop
          </button>
        </p>
      )}
      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
      <form onSubmit={submit} className="stack" style={{ gap: 8 }}>
        <TextField label="Your question" hideLabel value={question} onChange={setQuestion} mic placeholder="Type or speak a question" maxLength={2000} />
        <button type="submit" className="btn btn--outline" disabled={!question.trim() || !!busy}>
          Ask
        </button>
      </form>
    </section>
  )
}

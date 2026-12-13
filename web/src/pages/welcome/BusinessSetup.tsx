// Welcome, business path (Main.dc.html): paste a website or Google Maps link, Clarity reads it, the owner checks
// what it read and fixes anything. Or type the details instead. Nothing is saved until the owner confirms.
import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { Cancelled, readProfile } from '../../api/client'
import { NotFound } from '../../components/Facts'
import { CheckIcon } from '../../components/Icons'
import { TextField } from '../../components/Inputs'
import { isMissing } from '../../lib/sources'
import { paths } from '../../routes'
import { emptyProgress, nextProgress, type Progress } from '../../state/progress'
import { saveProfile, useProfile } from '../../state/profile'

interface Draft {
  name: string
  kind: string
  area: string
  sells: string // what Clarity read, or what the owner typed
  wants: string
  link: string
}

const empty: Draft = { name: '', kind: '', area: '', sells: '', wants: '', link: '' }
const clean = (value: string | undefined) => (isMissing(value) ? '' : (value ?? '').trim())
const withProtocol = (link: string) => (/^https?:\/\//i.test(link.trim()) ? link.trim() : `https://${link.trim()}`)

export function BusinessSetup() {
  const profile = useProfile()
  const navigate = useNavigate()
  const own = profile?.stage === 'running' ? profile : null
  const [draft, setDraft] = useState<Draft>(
    own ? { name: own.name, kind: own.kind ?? '', area: own.area, sells: own.details ?? '', wants: '', link: own.link ?? '' } : empty,
  )
  const [step, setStep] = useState<'link' | 'review'>(own ? 'review' : 'link')
  const [editing, setEditing] = useState(false)
  const [reading, setReading] = useState<Progress | null>(null)
  const [error, setError] = useState('')
  const [readFrom, setReadFrom] = useState('') // the address Clarity read, when it read one
  const controller = useRef<AbortController | null>(null)
  useEffect(() => () => controller.current?.abort(), [])

  const set = (key: keyof Draft) => (value: string) => setDraft((d) => ({ ...d, [key]: value }))

  const read = async () => {
    const link = draft.link.trim()
    if (!link) return
    controller.current?.abort()
    const mine = new AbortController()
    controller.current = mine
    setError('')
    setReading(emptyProgress)
    try {
      const result = await readProfile(link, { signal: mine.signal, onEvent: (event) => setReading((p) => nextProgress(p ?? emptyProgress, event)) })
      const found = result.profile
      if (!found || (isMissing(found.name) && isMissing(found.area))) {
        setError("Clarity couldn't read a business from that link. Check it, or type your details instead.")
        setReading(null)
        return
      }
      const website = /^https?:\/\//.test(found.website) ? found.website : withProtocol(link)
      setDraft({ name: clean(found.name), kind: clean(found.kind), area: clean(found.area), sells: clean(found.summary), wants: '', link: website })
      setReadFrom(website)
      setEditing(false)
      setReading(null)
      setStep('review')
    } catch (e) {
      if (e instanceof Cancelled) return
      setError(e instanceof Error ? e.message : 'Something went wrong. Try again.')
      setReading(null)
    }
  }

  const stop = () => {
    controller.current?.abort()
    setReading(null)
  }

  const confirm = () => {
    const details = [draft.sells.trim(), draft.wants.trim() && `What I want right now: ${draft.wants.trim()}`].filter(Boolean).join('\n\n')
    saveProfile({ name: draft.name.trim(), kind: draft.kind.trim().replace(/^./, (c) => c.toUpperCase()), area: draft.area.trim(), details, stage: 'running', link: draft.link.trim() })
    navigate(paths.home)
  }

  if (step === 'link') {
    return (
      <div className="stack" style={{ gap: 18 }}>
        <form
          className="stack"
          style={{ gap: 8 }}
          onSubmit={(e) => {
            e.preventDefault()
            void read()
          }}
        >
          <TextField label="Website or Google Maps link" value={draft.link} onChange={set('link')} mic placeholder="ballardcupcake.com" />
          <button type="submit" className="btn btn--primary btn--lg" disabled={!draft.link.trim() || !!reading}>
            Read it
          </button>
        </form>
        {reading && (
          <div className="read-card" role="status">
            <span className="step__icon spinner" aria-hidden="true" />
            <span style={{ flex: 1, minWidth: 0, overflowWrap: 'anywhere' }}>
              {reading.lastLabel ? `Searching: ${reading.lastLabel}` : 'Opening the link'}
            </span>
            <button type="button" className="btn btn--quiet" onClick={stop}>
              Stop
            </button>
          </div>
        )}
        {error && (
          <p className="alert" role="alert">
            {error}
          </p>
        )}
        <span className="small" style={{ fontSize: 13 }}>
          No website?{' '}
          <button
            type="button"
            className="link-btn"
            onClick={() => {
              setDraft({ ...empty, link: draft.link })
              setEditing(true)
              setStep('review')
            }}
          >
            Type your name and neighborhood
          </button>
        </span>
      </div>
    )
  }

  const ready = draft.name.trim() !== '' && draft.area.trim() !== ''
  return (
    <div className="stack" style={{ gap: 18 }}>
      <div className="read-card read-card--col">
        <div className="read-card__head">
          <CheckIcon size={16} />
          {readFrom ? "Here's what we read. Does it look right?" : own && !editing ? 'Your profile. Does it look right?' : 'Your details'}
        </div>
        {editing ? (
          <div className="stack" style={{ gap: 12 }}>
            <TextField label="Business name" value={draft.name} onChange={set('name')} required />
            <TextField label="What kind of business" hint="For example: cupcake shop" value={draft.kind} onChange={set('kind')} />
            <TextField label="Neighborhood and city" hint="For example: Ballard, Seattle" value={draft.area} onChange={set('area')} required mic />
            <TextField label="What you sell, and your prices" value={draft.sells} onChange={set('sells')} multiline mic />
            <TextField label="What you want right now (optional)" value={draft.wants} onChange={set('wants')} multiline mic />
          </div>
        ) : (
          <dl className="read-rows">
            <dt>Business</dt>
            <dd style={{ fontWeight: 600 }}>
              {draft.name ? [draft.name, draft.kind.toLowerCase()].filter(Boolean).join(', ') : <NotFound>Name not found. Edit details.</NotFound>}
            </dd>
            <dt>Where</dt>
            <dd>{draft.area || <NotFound>Not found. Edit details.</NotFound>}</dd>
            <dt>Sells</dt>
            <dd>{draft.sells || <NotFound>Not on the page. Add it if you like.</NotFound>}</dd>
            <dt>Wants</dt>
            <dd>{draft.wants || <span className="muted-italic">Not on the site. Add it if you like.</span>}</dd>
          </dl>
        )}
        {readFrom && !editing && (
          <span className="small">
            Read from{' '}
            <a href={readFrom} target="_blank" rel="noopener noreferrer">
              {readFrom.replace(/^https?:\/\/(www\.)?/, '').replace(/\/$/, '')}
            </a>
          </span>
        )}
      </div>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'center' }}>
        <button type="button" className="btn btn--primary btn--lg" style={{ flex: '1 1 200px' }} disabled={!ready} onClick={confirm}>
          {own && !readFrom ? 'Save and go home' : "Looks right, let's go"}
        </button>
        <button type="button" className="btn btn--quiet" onClick={() => setEditing((e) => !e)}>
          {editing ? 'Done editing' : 'Edit details'}
        </button>
      </div>
      <span className="small" style={{ fontSize: 13 }}>
        {step === 'review' && (
          <button
            type="button"
            className="link-btn"
            onClick={() => {
              setStep('link')
              setError('')
            }}
          >
            Read a different link
          </button>
        )}
        {own && (
          <>
            {' · '}
            <Link to={paths.home}>Cancel</Link>
          </>
        )}
      </span>
    </div>
  )
}

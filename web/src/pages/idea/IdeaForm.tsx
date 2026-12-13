// The idea form (MainIdea.dc.html): the idea in the owner's own words, where, and cheaper ways to start.
// Used by the Welcome page and by the idea test's own start page.
import { useState, type FormEvent } from 'react'
import { TextField } from '../../components/Inputs'

const CHEAPER_WAYS = ['Markets and pop-ups', 'Shared kitchen', 'Home kitchen', 'Not sure yet']

export interface IdeaAnswers {
  idea: string
  area: string
  details: string // the cheaper ways the owner picked, as a sentence for the job
}

export function IdeaForm({
  initial,
  submitLabel = 'Test my idea',
  onSubmit,
}: {
  initial?: { idea?: string; area?: string }
  submitLabel?: string
  onSubmit: (answers: IdeaAnswers) => void
}) {
  const [idea, setIdea] = useState(initial?.idea ?? '')
  const [area, setArea] = useState(initial?.area ?? '')
  const [ways, setWays] = useState<string[]>([])
  const ready = idea.trim() !== '' && area.trim() !== ''

  const toggle = (way: string) => setWays((now) => (now.includes(way) ? now.filter((w) => w !== way) : [...now, way]))
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (!ready) return
    onSubmit({
      idea: idea.trim(),
      area: area.trim(),
      details: ways.length ? `Ways I might start more cheaply: ${ways.join(', ')}.` : '',
    })
  }

  return (
    <form onSubmit={submit} className="stack" style={{ gap: 16 }}>
      <TextField
        label="Your idea, in your own words"
        hint="For example: a cupcake business, starting small, with gluten-free options."
        value={idea}
        onChange={setIdea}
        multiline
        mic
        required
      />
      <TextField label="Where" hint="Neighborhood and city, for example Ballard, Seattle" value={area} onChange={setArea} mic required />
      <div className="field" role="group" aria-labelledby="cheaper-label">
        <span id="cheaper-label" className="field__label">
          A cheaper way to start? <span style={{ fontWeight: 400, color: 'var(--muted)' }}>Optional, pick any</span>
        </span>
        <div className="pills">
          {CHEAPER_WAYS.map((way) => (
            <button key={way} type="button" className="pill" aria-pressed={ways.includes(way)} onClick={() => toggle(way)}>
              {way}
            </button>
          ))}
        </div>
      </div>
      <button type="submit" className="btn btn--primary btn--lg" disabled={!ready}>
        {submitLabel}
      </button>
      <span className="small" style={{ fontSize: 13, lineHeight: 1.5 }}>
        In 1 to 4 minutes: a plain verdict, real startup costs and permit rules for your city, and cheap ways to test it first. You can
        stop it any time.
      </span>
    </form>
  )
}

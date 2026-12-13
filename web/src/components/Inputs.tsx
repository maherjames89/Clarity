// Text inputs with the mic button. Speaking is a real way owners will use Clarity: where the browser supports
// speech recognition the mic dictates into the box; elsewhere it is disabled with an explanation.
import { useEffect, useId, useRef, useState } from 'react'
import { MicIcon } from './Icons'

interface Recognition {
  lang: string
  interimResults: boolean
  continuous: boolean
  start(): void
  stop(): void
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null
  onend: (() => void) | null
  onerror: (() => void) | null
}

function speechRecognition(): (new () => Recognition) | undefined {
  const w = window as unknown as Record<string, unknown>
  return (w.SpeechRecognition ?? w.webkitSpeechRecognition) as (new () => Recognition) | undefined
}

/** A 56px (or 44px with small) mic button. onText receives what was said. */
export function MicButton({ onText, small = false }: { onText: (text: string) => void; small?: boolean }) {
  const [listening, setListening] = useState(false)
  const recognition = useRef<Recognition | null>(null)
  const Speech = typeof window === 'undefined' ? undefined : speechRecognition()
  useEffect(() => () => recognition.current?.stop(), [])

  const toggle = () => {
    if (!Speech) return
    if (listening) {
      recognition.current?.stop()
      return
    }
    const r = new Speech()
    r.lang = navigator.language || 'en-US'
    r.interimResults = false
    r.continuous = false
    r.onresult = (event) => {
      const text = Array.from(event.results)
        .map((result) => result[0]?.transcript ?? '')
        .join(' ')
        .trim()
      if (text) onText(text)
    }
    r.onend = r.onerror = () => setListening(false)
    recognition.current = r
    setListening(true)
    r.start()
  }

  return (
    <button
      type="button"
      className={small ? 'mic mic--sm' : 'mic'}
      onClick={toggle}
      disabled={!Speech}
      aria-pressed={listening}
      aria-label={listening ? 'Stop listening' : 'Speak instead'}
      title={Speech ? undefined : "Your browser doesn't support speaking here. Try Chrome or Safari."}
    >
      <MicIcon />
    </button>
  )
}

/** Adds spoken text to what is already typed. */
function appendSpoken(current: string, spoken: string) {
  return current.trim() ? `${current.trim()} ${spoken}` : spoken
}

/**
 * A labelled text box with the mic button beside it. multiline gives a textarea.
 * <TextField label="What matters to you" value={v} onChange={setV} mic />
 */
export function TextField({
  label,
  hint,
  value,
  onChange,
  placeholder,
  multiline = false,
  mic = false,
  hideLabel = false,
  required = false,
  maxLength = 2000,
}: {
  label: string
  hint?: string
  value: string
  onChange: (value: string) => void
  placeholder?: string
  multiline?: boolean
  mic?: boolean
  hideLabel?: boolean
  required?: boolean
  maxLength?: number // the API accepts at most 2000 characters per text field
}) {
  const id = useId()
  const hintId = hint ? `${id}-hint` : undefined
  const common = {
    id,
    value,
    placeholder,
    required,
    maxLength,
    'aria-describedby': hintId,
    onChange: (e: { target: { value: string } }) => onChange(e.target.value),
  }
  return (
    <div className="field">
      <label htmlFor={id} className={hideLabel ? 'visually-hidden' : 'field__label'}>
        {label}
      </label>
      {hint && (
        <span id={hintId} className="field__hint">
          {hint}
        </span>
      )}
      <div className="input-row">
        {multiline ? <textarea className="textarea" rows={3} {...common} /> : <input className="input" {...common} />}
        {mic && <MicButton small onText={(text) => onChange(appendSpoken(value, text))} />}
      </div>
    </div>
  )
}

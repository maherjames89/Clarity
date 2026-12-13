// Anything Clarity judges (fit score, verdict, pros and cons, pitch, next step) goes in an indigo Suggestion
// panel labelled "Clarity suggests", or in a ScoreBadge. Never put a sourced fact in here.
import type { ReactNode } from 'react'

export function Suggestion({
  label = 'Clarity suggests',
  children,
  className = '',
  as: Tag = 'div',
}: {
  label?: string // e.g. "Clarity suggests · why this angle"
  children: ReactNode
  className?: string
  as?: 'div' | 'section' | 'aside'
}) {
  return (
    <Tag className={`suggest ${className}`}>
      <span className="suggest__label">{label}</span>
      {children}
    </Tag>
  )
}

/** Clarity's fit score, e.g. "8/10". Scores under `low` are greyed. Renders nothing for 0 (no score given). */
export function ScoreBadge({ score, out = 10, low = 6 }: { score: number; out?: number; low?: number }) {
  if (!score) return null
  return (
    <span className={score < low ? 'score score--low' : 'score'} aria-label={`Clarity's fit score: ${score} out of ${out}`}>
      {score}/{out}
    </span>
  )
}

/** The legend at the top of a results page: what a chip and an indigo block mean. */
export function FactLegend() {
  return (
    <div className="legend">
      <span>
        <span className="src" style={{ margin: 0 }} aria-hidden="true">
          1
        </span>
        Fact, click for source
      </span>
      <span>
        <span className="legend__swatch" aria-hidden="true" />
        Clarity's suggestion
      </span>
    </div>
  )
}

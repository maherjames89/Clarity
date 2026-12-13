// Facts and missing values (rules 1 and 2 of docs/design/README.md).
// A fact is plain text followed by a numbered green SourceChip that links to the page it came from.
// A missing value is grey dashed "Not found" / "Not published", never a guess.
import type { ReactNode } from 'react'
import { isMissing, type SourceIndex } from '../lib/sources'
import { shortUrl } from '../state/progress'

/** The small green numbered chip. Renders nothing without a url: no source, no chip. */
export function SourceChip({ url, n }: { url: string | null | undefined; n: number }) {
  if (!url || n <= 0) return null
  return (
    <a className="src" href={url} target="_blank" rel="noopener noreferrer" aria-label={`Source ${n}: ${shortUrl(url)}`}>
      {n}
    </a>
  )
}

/** "Not found" / "Not published" in grey dashed. variant "box" draws a dashed box instead of an underline. */
export function NotFound({ children = 'Not found', variant = 'inline' }: { children?: ReactNode; variant?: 'inline' | 'box' }) {
  return <span className={variant === 'box' ? 'missing missing--box' : 'missing'}>{children}</span>
}

/**
 * One fact: the value and its source chip, or NotFound when the value is missing.
 * <Fact value={event.fee} url={event.url} sources={sources} missing="Not published" />
 */
export function Fact({
  value,
  url,
  sources,
  missing = 'Not published',
  children,
}: {
  value: string | null | undefined
  url?: string | null
  sources: SourceIndex
  missing?: string
  children?: ReactNode // optional custom rendering of the value
}) {
  if (isMissing(value)) return <NotFound>{missing}</NotFound>
  return (
    <>
      {children ?? value}
      <SourceChip url={url} n={sources.number(url)} />
    </>
  )
}

/** "Sources: 1 example.org/vendors · 2 instagram.com/x" under a block of facts. */
export function SourceLine({ items, label = 'Sources' }: { items: { n: number; url: string }[]; label?: string }) {
  if (!items.length) return null
  return (
    <p className="sources">
      {label}:{' '}
      {items.map((item, i) => (
        <span key={item.url}>
          {i > 0 && ' · '}
          <a href={item.url} target="_blank" rel="noopener noreferrer">
            {item.n} {shortUrl(item.url)}
          </a>
        </span>
      ))}
    </p>
  )
}

/** Text with [placeholders] marked in orange: what only the owner knows (rule 4). */
export function WithPlaceholders({ text }: { text: string }) {
  const parts = text.split(/(\[[^\]]+\])/g)
  return (
    <>
      {parts.map((part, i) =>
        /^\[[^\]]+\]$/.test(part) ? (
          <span key={i} className="fill">
            {part}
          </span>
        ) : (
          part
        ),
      )}
    </>
  )
}

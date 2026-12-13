// A small markdown renderer for the plan and the chat answers: headings, paragraphs, lists, tables, bold,
// links and [placeholders]. No dependencies; it never renders raw HTML. Links become numbered source chips and
// [placeholders] turn orange (what only the owner knows).
import type { ReactNode } from 'react'
import { SourceChip } from '../components/Facts'
import type { SourceIndex } from './sources'

const INLINE = /\*\*(.+?)\*\*|\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)|\[([^\]]+)\]|(https?:\/\/[^\s)<]+)/g

/** Link text that only says "this is a source", so the chip alone is enough. */
const PLAIN_LINK = /^(source|sources|link|here|page|\d+|https?:.*)$/i

function inline(text: string, sources: SourceIndex, key: string): ReactNode[] {
  const out: ReactNode[] = []
  let last = 0
  let n = 0
  for (const m of text.matchAll(INLINE)) {
    if (m.index > last) out.push(text.slice(last, m.index))
    const k = `${key}-${n++}`
    if (m[1] !== undefined) out.push(<b key={k}>{inline(m[1], sources, k)}</b>)
    else if (m[3] !== undefined) {
      const label = m[2]
      const chip = <SourceChip key={`${k}c`} url={m[3]} n={sources.number(m[3])} />
      out.push(...(PLAIN_LINK.test(label.trim()) ? [chip] : [label, chip]))
    } else if (m[4] !== undefined) {
      out.push(
        <span key={k} className="fill">
          [{m[4]}]
        </span>,
      )
    } else {
      const url = m[5].replace(/[.,;]+$/, '')
      out.push(<SourceChip key={k} url={url} n={sources.number(url)} />)
      if (url.length < m[5].length) out.push(m[5].slice(url.length))
    }
    last = m.index + m[0].length
  }
  if (last < text.length) out.push(text.slice(last))
  return out
}

function cells(line: string) {
  return line
    .trim()
    .replace(/^\||\|$/g, '')
    .split('|')
    .map((c) => c.trim())
}

export function Markdown({ text, sources }: { text: string; sources: SourceIndex }) {
  const lines = text.replace(/\r/g, '').split('\n')
  const blocks: ReactNode[] = []
  let i = 0
  while (i < lines.length) {
    const line = lines[i]
    const key = `b${i}`
    if (!line.trim()) {
      i++
    } else if (/^#{1,4}\s/.test(line)) {
      const level = line.match(/^#+/)![0].length
      const body = inline(line.replace(/^#+\s*/, ''), sources, key)
      blocks.push(level === 1 ? <h2 key={key} className="doc__title">{body}</h2> : <h3 key={key} className="eyebrow doc__h">{body}</h3>)
      i++
    } else if (/^\s*\|/.test(line) && /^\s*\|[\s:|-]+\|\s*$/.test(lines[i + 1] ?? '')) {
      const head = cells(line)
      const rows: string[][] = []
      i += 2
      while (i < lines.length && /^\s*\|/.test(lines[i])) rows.push(cells(lines[i++]))
      blocks.push(
        <div key={key} className="table-wrap">
          <table className="t">
            <thead>
              <tr>
                {head.map((h, c) => (
                  <th key={c} scope="col">
                    {inline(h, sources, `${key}h${c}`)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, r) => (
                <tr key={r}>
                  {row.map((cell, c) => (
                    <td key={c}>{inline(cell, sources, `${key}r${r}c${c}`)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>,
      )
    } else if (/^\s*([-*•]|\d+[.)])\s+/.test(line)) {
      const ordered = /^\s*\d+[.)]/.test(line)
      const items: string[] = []
      while (i < lines.length && /^\s*([-*•]|\d+[.)])\s+/.test(lines[i])) items.push(lines[i++].replace(/^\s*([-*•]|\d+[.)])\s+/, ''))
      const List = ordered ? 'ol' : 'ul'
      blocks.push(
        <List key={key} className="doc__list">
          {items.map((item, n) => (
            <li key={n}>{inline(item, sources, `${key}i${n}`)}</li>
          ))}
        </List>,
      )
    } else {
      const para: string[] = []
      while (
        i < lines.length &&
        lines[i].trim() &&
        !/^#{1,4}\s/.test(lines[i]) &&
        !/^\s*\|/.test(lines[i]) &&
        !/^\s*([-*•]|\d+[.)])\s+/.test(lines[i])
      )
        para.push(lines[i++])
      blocks.push(<p key={key}>{inline(para.join(' '), sources, key)}</p>)
    }
  }
  return <>{blocks}</>
}

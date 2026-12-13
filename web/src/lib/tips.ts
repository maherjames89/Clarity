import type { TagKind } from '../components/Tag'

/**
 * Guess a tip's kind from its words. The outreach report's tips are plain strings (see README gaps), so this
 * only picks a label colour; the text itself is shown unchanged.
 */
export function tipKind(text: string): { kind: TagKind; label: string } {
  const t = text.toLowerCase()
  if (/conflict|differ|disagree|but .* says|mismatch|two different/.test(t)) return { kind: 'conflict', label: 'Conflict' }
  if (/not (found|published|confirmed|stated|listed|clear|on the)|unconfirmed|isn.t (published|listed|clear)|unknown|no source|no .* (was |were )?(found|published|listed)/.test(t))
    return { kind: 'missing', label: 'Not found' }
  if (/at the (stall|booth|table)|sign.?up|collect email/.test(t)) return { kind: 'stall', label: 'At the stall' }
  return { kind: 'check', label: 'Check' }
}

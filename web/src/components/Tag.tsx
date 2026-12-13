// Small labels on tips and checks. conflict = amber, missing = grey dashed, stall = green, check = neutral.
import type { ReactNode } from 'react'
import { CheckIcon } from './Icons'
import type { PreferenceCheck } from '../api/types'

export type TagKind = 'conflict' | 'missing' | 'stall' | 'check'

export function Tag({ kind, children }: { kind: TagKind; children: ReactNode }) {
  return <span className={`tag tag--${kind}`}>{children}</span>
}

/** One preference checked against an event's sources: Confirmed, Not confirmed or Does not meet. */
export function CheckChip({ check }: { check: PreferenceCheck }) {
  const title = check.evidence || undefined
  if (check.status === 'Confirmed')
    return (
      <li className="check check--yes" title={title}>
        <CheckIcon size={12} />
        {check.preference}
      </li>
    )
  if (check.status === 'Does not meet')
    return (
      <li className="check check--no" title={title}>
        Does not meet: {check.preference}
      </li>
    )
  return (
    <li className="check check--unknown" title={title}>
      ? {check.preference}: not confirmed
    </li>
  )
}

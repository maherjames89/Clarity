// /idea: the newest idea test result, or the start form when there is none (or ?change=<id> to edit the idea).
// /idea/:id: one saved result.
import { useParams, useSearchParams } from 'react-router'
import { Page, PageHeader } from '../../components/AppShell'
import { findResult, useSaved } from '../../state/saved'
import { IdeaResult } from './IdeaResult'
import { IdeaStart } from './IdeaStart'

export function IdeaPage() {
  const { id } = useParams()
  const [search] = useSearchParams()
  const saved = useSaved()
  const change = search.get('change')

  if (change !== null) {
    const from = findResult(saved, 'feasibility', change || undefined)
    return <IdeaStart key={change} initial={from ? { idea: from.business.name, area: from.business.area } : undefined} />
  }
  const result = findResult(saved, 'feasibility', id)
  if (id && !result) {
    return (
      <Page>
        <PageHeader title="Result not found" lede="It may have been cleared from this browser." />
      </Page>
    )
  }
  if (!result) return <IdeaStart />
  return <IdeaResult key={result.id} result={result} />
}

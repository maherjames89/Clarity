// /competitors: the newest competitors result, or the start form when there is none (or ?change=<id>).
// /competitors/:id: one saved result.
import { useParams, useSearchParams } from 'react-router'
import { Page, PageHeader } from '../../components/AppShell'
import { findResult, useSaved } from '../../state/saved'
import { CompetitorsResult } from './CompetitorsResult'
import { CompetitorsStart } from './CompetitorsStart'

export function CompetitorsPage() {
  const { id } = useParams()
  const [search] = useSearchParams()
  const saved = useSaved()
  const change = search.get('change')

  if (change !== null) {
    const from = findResult(saved, 'competitors', change || undefined)
    return <CompetitorsStart key={change} initial={from?.extra ?? ''} />
  }
  const result = findResult(saved, 'competitors', id)
  if (id && !result) {
    return (
      <Page>
        <PageHeader title="Result not found" lede="It may have been cleared from this browser." />
      </Page>
    )
  }
  if (!result) return <CompetitorsStart />
  return <CompetitorsResult key={result.id} result={result} />
}

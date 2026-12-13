// /events: the newest events result, or the start form when there is none (or ?change=<id> to edit the ask).
// /events/:id: one saved result.
import { useParams, useSearchParams } from 'react-router'
import { Page, PageHeader } from '../../components/AppShell'
import { findResult, useSaved } from '../../state/saved'
import { EventsResult } from './EventsResult'
import { EventsStart } from './EventsStart'

export function EventsPage() {
  const { id } = useParams()
  const [search] = useSearchParams()
  const saved = useSaved()
  const change = search.get('change')

  if (change !== null) {
    const from = findResult(saved, 'events', change || undefined)
    return <EventsStart key={change} initial={from?.extra ?? ''} />
  }
  const result = findResult(saved, 'events', id)
  if (id && !result) {
    return (
      <Page>
        <PageHeader title="Result not found" lede="It may have been cleared from this browser." />
      </Page>
    )
  }
  if (!result) return <EventsStart />
  return <EventsResult key={result.id} result={result} />
}

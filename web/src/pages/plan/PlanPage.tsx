// One-page business plan (Plan.dc.html): written by the API from an idea test's report, shown with the owner's
// [placeholders] in orange, a form to fill them in (done here, nothing is sent), and follow-up questions.
// /plan is the newest idea test; /plan/:id is the idea test with that id.
import { Link, useParams } from 'react-router'
import { Page, PageHeader } from '../../components/AppShell'
import { findResult, useSaved } from '../../state/saved'
import { paths } from '../../routes'
import { PlanView } from './PlanView'

export function PlanPage() {
  const { id } = useParams()
  const saved = useSaved()
  const result = findResult(saved, 'feasibility', id)
  if (!result) {
    return (
      <Page>
        <PageHeader
          title={id ? 'Idea test not found' : 'Your one-page plan'}
          lede={id ? 'It may have been cleared from this browser.' : 'The plan is built from an idea test, and there is none yet.'}
        />
        <Link to={paths.idea} className="btn btn--primary" style={{ alignSelf: 'flex-start' }}>
          Test an idea first
        </Link>
      </Page>
    )
  }
  return <PlanView key={result.id} result={result} />
}

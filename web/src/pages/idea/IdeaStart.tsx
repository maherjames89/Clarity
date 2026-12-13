// Start an idea test: the idea, where, and cheaper ways to start, then the live-run page.
import { Link, Navigate, useNavigate } from 'react-router'
import { Page, PageHeader } from '../../components/AppShell'
import { paths } from '../../routes'
import { saveProfile, useProfile } from '../../state/profile'
import { useRun } from '../../state/run'
import { IdeaForm } from './IdeaForm'
import { startIdeaTest } from './startIdea'

export function IdeaStart({ initial }: { initial?: { idea?: string; area?: string } }) {
  const profile = useProfile()
  const run = useRun()
  const navigate = useNavigate()
  if (!profile) return <Navigate to={paths.welcome} replace />
  // An idea-stage profile already holds the idea; a business owner testing a new idea starts from a blank box.
  const start = initial ?? { idea: profile.stage === 'idea' ? profile.name : '', area: profile.area }

  return (
    <Page>
      <PageHeader title={profile.stage === 'idea' ? 'Test my idea' : 'Test a new idea'} lede='"Is this worth my money?"' />
      {run?.job === 'feasibility' && run.status === 'running' && (
        <p className="alert" role="status">
          An idea test is already running. <Link to={paths.run('feasibility')}>See its progress</Link>
        </p>
      )}
      <div className="card card--pad" style={{ maxWidth: 640 }}>
        <IdeaForm
          initial={start}
          onSubmit={({ idea, area, details }) => {
            if (profile.stage === 'idea') saveProfile({ ...profile, name: idea, area, details })
            startIdeaTest({ name: idea, area, details })
            navigate(paths.run('feasibility'))
          }}
        />
      </div>
    </Page>
  )
}

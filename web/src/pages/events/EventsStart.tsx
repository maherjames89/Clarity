// Start a Find events run: the owner's own words about what matters, then the live-run page.
// Not a designed screen (Home's ask box normally starts it); kept plain and reusable.
import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router'
import { Page, PageHeader } from '../../components/AppShell'
import { TextField } from '../../components/Inputs'
import { ProfileForm } from '../../components/ProfileForm'
import { paths } from '../../routes'
import { toBusiness, useProfile } from '../../state/profile'
import { startRun, useRun } from '../../state/run'

export function EventsStart({ initial = '' }: { initial?: string }) {
  const profile = useProfile()
  const run = useRun()
  const navigate = useNavigate()
  const [extra, setExtra] = useState(initial)

  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (!profile) return
    void startRun('events', { business: toBusiness(profile), extra: extra.trim() })
    navigate(paths.run('events'))
  }

  return (
    <Page>
      <PageHeader title="Find events" lede='"Where can I sell next, and how do I get a spot?"' />
      {run?.job === 'events' && run.status === 'running' && (
        <p className="alert" role="status">
          A search is already running. <Link to={paths.run('events')}>See its progress</Link>
        </p>
      )}
      {!profile ? (
        <>
          <p className="lede">First, tell Clarity about your business. You only do this once.</p>
          <ProfileForm />
        </>
      ) : (
        <form onSubmit={submit} className="card card--pad" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <TextField
            label="Tell us what matters to you (optional)"
            hint="In your own words, for example: weekends only, indoor with tables provided, at least three weeks to prepare."
            value={extra}
            onChange={setExtra}
            multiline
            mic
          />
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, alignItems: 'center' }}>
            <button type="submit" className="btn btn--primary btn--lg">
              Find events
            </button>
            <span className="small" style={{ fontSize: 13 }}>
              Looks at the next 90 days. Takes 1 to 4 minutes, and you can stop it any time.
            </span>
          </div>
        </form>
      )}
    </Page>
  )
}

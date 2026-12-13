// Start a competitors run: what the owner sells and charges (for the price check) and the job's own switches,
// then the live-run page. Not a designed screen; kept plain like the events start form.
import { useEffect, useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router'
import { getJobs } from '../../api/client'
import type { JobInfo } from '../../api/types'
import { Page, PageHeader } from '../../components/AppShell'
import { TextField } from '../../components/Inputs'
import { paths } from '../../routes'
import { toBusiness, useProfile } from '../../state/profile'
import { startRun, useRun } from '../../state/run'

export function CompetitorsStart({ initial = '' }: { initial?: string }) {
  const profile = useProfile()
  const run = useRun()
  const navigate = useNavigate()
  const [extra, setExtra] = useState(initial)
  const [info, setInfo] = useState<JobInfo | null>(null)
  const [options, setOptions] = useState<Record<string, boolean>>({})

  // The job's switches come from the API so the form never goes out of step with the backend. If they can't be
  // loaded the form still works with the backend's defaults. Price watch needs an account, so it is not offered.
  useEffect(() => {
    let live = true
    getJobs()
      .then((jobs) => {
        const job = jobs.find((j) => j.name === 'competitors')
        if (!live || !job) return
        setInfo(job)
        setOptions(Object.fromEntries(job.options.map((o) => [o.key, o.default])))
      })
      .catch(() => undefined)
    return () => {
      live = false
    }
  }, [])

  if (!profile) return <Navigate to={paths.welcome} replace />

  const submit = (event: FormEvent) => {
    event.preventDefault()
    void startRun('competitors', { business: toBusiness(profile), extra: extra.trim(), options: { ...options, watch: false } })
    navigate(paths.run('competitors'))
  }
  const switches = info?.options.filter((o) => o.key !== 'watch') ?? []

  return (
    <Page>
      <PageHeader title="Size up competitors" lede={`"${profile.stage === 'idea' ? 'Who would I be up against, and what do they charge?' : "Who's nearby, and what do they charge?"}"`} />
      {run?.job === 'competitors' && run.status === 'running' && (
        <p className="alert" role="status">
          A search is already running. <Link to={paths.run('competitors')}>See its progress</Link>
        </p>
      )}
      <form onSubmit={submit} className="card card--pad stack" style={{ gap: 16, maxWidth: 720 }}>
        <TextField
          label={info?.input_label ?? 'What do you sell, and what do you charge? (optional, for a price check)'}
          hint="For example: cupcakes at $5 each, box of 6 for $27. Leave it empty to see the market without a price check."
          value={extra}
          onChange={setExtra}
          multiline
          mic
        />
        {switches.length > 0 && (
          <fieldset className="switches">
            <legend className="field__label">How deep to look</legend>
            {switches.map((o) => (
              <label key={o.key}>
                <input type="checkbox" checked={!!options[o.key]} onChange={(e) => setOptions((now) => ({ ...now, [o.key]: e.target.checked }))} />
                <span>
                  {o.label}
                  <small>{o.help}</small>
                </span>
              </label>
            ))}
          </fieldset>
        )}
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, alignItems: 'center' }}>
          <button type="submit" className="btn btn--primary btn--lg">
            {info?.button ?? 'Check the market'}
          </button>
          <span className="small" style={{ fontSize: 13 }}>
            Takes 1 to 4 minutes, and you can stop it any time.
          </span>
        </div>
      </form>
    </Page>
  )
}

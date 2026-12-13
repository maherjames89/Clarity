// Home (Home.dc.html / HomeIdea.dc.html): the ask box, the job cards, and recent results from this browser.
// The business path leads with Find events; the idea path leads with the idea test.
import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router'
import { Page } from '../components/AppShell'
import { BulbIcon, CalendarIcon, ChartIcon } from '../components/Icons'
import { TextField } from '../components/Inputs'
import { JobCard } from '../components/JobCard'
import { isMissing } from '../lib/sources'
import { paths } from '../routes'
import { toBusiness, useProfile, type Profile } from '../state/profile'
import { startRun } from '../state/run'
import { useSaved, type SavedResult } from '../state/saved'

function ago(iso: string) {
  const days = Math.floor((Date.now() - new Date(iso).getTime()) / 86_400_000)
  if (days <= 0) return 'Today'
  if (days === 1) return 'Yesterday'
  return `${days} days ago`
}

/** One line for a saved result: where it goes, what to call it, and what it is. */
function describe(r: SavedResult): { to: string; title: string; sub: string } {
  switch (r.job) {
    case 'events': {
      const report = (r as SavedResult<'events'>).report
      const n = report.events?.length ?? 0
      const top = report.events?.[0]?.name
      return { to: paths.eventsResult(r.id), title: `${n} event${n === 1 ? '' : 's'} found`, sub: `Find events${top ? ` · top pick: ${top}` : ''}` }
    }
    case 'outreach':
      return {
        to: r.about ? paths.eventsResult(r.about.resultId) : paths.events,
        title: r.about ? `Email to ${r.about.eventName}` : 'Email draft',
        sub: 'Email draft from Find events · not sent',
      }
    case 'competitors': {
      const report = (r as SavedResult<'competitors'>).report
      const n = report.competitors?.length ?? 0
      const item = isMissing(report.compared_item) ? '' : ` · compared ${report.compared_item}`
      return { to: paths.competitorsResult(r.id), title: `${n} competitor${n === 1 ? '' : 's'} near ${r.business.area}`, sub: `Size up competitors${item}` }
    }
    case 'feasibility': {
      const report = (r as SavedResult<'feasibility'>).report
      return { to: paths.ideaResult(r.id), title: `${report.verdict}: ${report.headline}`, sub: `Idea test · ${r.business.name}` }
    }
  }
}

function RecentResults() {
  const saved = useSaved()
  if (!saved.length) return null
  return (
    <section className="stack" style={{ gap: 14 }}>
      <h2 className="eyebrow">Recent results</h2>
      <div className="list-card rows" style={{ padding: '2px 20px' }}>
        {saved.slice(0, 6).map((r) => {
          const line = describe(r)
          return (
            <Link key={r.id} to={line.to} className="recent">
              <span className="recent__text">
                <span className="recent__title">{line.title}</span>
                <span className="recent__sub">{line.sub}</span>
              </span>
              <span className="small">{ago(r.createdAt)}</span>
            </Link>
          )
        })}
      </div>
    </section>
  )
}

function AskBox({ profile, idea }: { profile: Profile; idea: boolean }) {
  const navigate = useNavigate()
  const [ask, setAsk] = useState('')
  const submit = (event: FormEvent) => {
    event.preventDefault()
    const text = ask.trim()
    if (!text) return
    if (idea) {
      // The idea test reads the owner's words from the profile's details, so the question goes in there for this run.
      const business = toBusiness(profile)
      void startRun('feasibility', { business: { ...business, details: [business.details, `My question: ${text}`].filter(Boolean).join('\n\n') } })
      navigate(paths.run('feasibility'))
    } else {
      void startRun('events', { business: toBusiness(profile), extra: text })
      navigate(paths.run('events'))
    }
  }
  return (
    <form onSubmit={submit} className="stack" style={{ gap: 10 }}>
      <div className="input-row">
        <div style={{ flex: '1 1 360px', minWidth: 0 }}>
          <TextField
            label="Ask Clarity"
            hideLabel
            value={ask}
            onChange={setAsk}
            mic
            placeholder={
              idea ? 'Ask anything, e.g. what permits does a home bakery need in Seattle?' : 'Say it in your own words, e.g. weekend indoor markets with tables provided'
            }
          />
        </div>
        <button type="submit" className="btn btn--primary btn--xl" disabled={!ask.trim()}>
          Go
        </button>
      </div>
      <span className="small" style={{ fontSize: 13 }}>
        {idea
          ? 'Start with the idea test. The other two are most useful once you have a verdict.'
          : 'Go looks for events that match your words. Or pick a job below. Each run takes 1 to 4 minutes, and you can stop it any time.'}
      </span>
    </form>
  )
}

export function Home() {
  const profile = useProfile()
  if (!profile) return <Navigate to={paths.welcome} replace />
  const idea = profile.stage === 'idea'

  return (
    <Page gap={32}>
      <section className="stack" style={{ gap: 16 }}>
        <h1 className="h1 h1--xl">{idea ? "Let's see if your idea can work" : 'What do you need this week?'}</h1>
        <AskBox profile={profile} idea={idea} />
      </section>

      <div className="grid-cards" style={{ gap: 14 }}>
        {idea ? (
          <>
            <JobCard to={paths.idea} icon={<BulbIcon />} title="Test my idea" question="Is this worth my money?" recommended />
            <JobCard to={paths.competitors} icon={<ChartIcon />} title="Size up competitors" question="Who would I be up against, and what do they charge?" />
            <JobCard to={paths.events} icon={<CalendarIcon />} title="Find a market to test it" question="Where could I try it for a weekend first?" />
          </>
        ) : (
          <>
            <JobCard to={paths.events} icon={<CalendarIcon />} title="Find events" question="Where can I sell next, and how do I get a spot?" recommended />
            <JobCard to={paths.competitors} icon={<ChartIcon />} title="Size up competitors" question="Who's nearby, and what do they charge?" />
            <JobCard to={paths.idea} icon={<BulbIcon />} title="Test a new idea" question="Is this worth my money?" />
          </>
        )}
      </div>

      <RecentResults />

      {idea && (
        <section className="stack" style={{ gap: 14 }}>
          <h2 className="eyebrow">What the idea test gives you</h2>
          <div className="card gives">
            <div>
              <b>A plain verdict</b>
              <span>Promising, possible with changes, or risky, with the reasons.</span>
            </div>
            <div>
              <b>Five factors, rated 1 to 5</b>
              <span>Demand, competition, startup costs, permits and pricing.</span>
            </div>
            <div>
              <b>Real costs and permit rules</b>
              <span>From the pages Clarity found, each with a link.</span>
            </div>
            <div>
              <b>Cheap ways to test it</b>
              <span>Then a one-page plan built only on real numbers.</span>
            </div>
          </div>
        </section>
      )}
    </Page>
  )
}

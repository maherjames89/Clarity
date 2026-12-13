// Welcome (Main.dc.html / MainIdea.dc.html): a landing page with its own header, not the app shell.
// "Where are you starting from?" picks the path; each path sets up the profile every job uses.
import { useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { LogoMark, MailIcon } from '../../components/Icons'
import { IdeaForm } from '../idea/IdeaForm'
import { startIdeaTest } from '../idea/startIdea'
import { paths } from '../../routes'
import { saveProfile, useProfile } from '../../state/profile'
import { BusinessSetup } from './BusinessSetup'

export function Welcome() {
  const profile = useProfile()
  const navigate = useNavigate()
  const [mode, setMode] = useState<'running' | 'idea'>(profile?.stage ?? 'running')

  return (
    <div className="welcome">
      <header className="welcome__bar">
        <Link to={profile ? paths.home : paths.welcome} className="logo" aria-label="Clarity">
          <LogoMark size={28} />
          <span aria-hidden="true" style={{ fontSize: 20 }}>
            Clarity
          </span>
        </Link>
        <nav aria-label="Site" className="welcome__nav">
          {profile && <Link to={paths.home}>Back to your home</Link>}
          <a href="#how">How it works</a>
          <a href="#sources">Where answers come from</a>
        </nav>
      </header>

      <main id="main" className="welcome__hero">
        <div className="welcome__pitch">
          <span className="welcome__badge">For home bakers, barbers, food carts, small shops, and people about to start one</span>
          <h1 className="welcome__h1">The research and sales help a bigger business gets.</h1>
          <p className="welcome__lede">
            Already open? Find markets to sell at and see what nearby rivals charge. Still deciding? Test whether your idea can work here
            before you spend. Every answer links to where it came from.
          </p>
        </div>

        <div className="welcome__card">
          <div className="stack" style={{ gap: 14 }}>
            <h2 className="h2" style={{ fontSize: 22 }}>
              Where are you starting from?
            </h2>
            <div className="choice" role="group" aria-label="Where are you starting from">
              <button type="button" className="choice__btn" aria-pressed={mode === 'running'} onClick={() => setMode('running')}>
                <span>I run a business</span>
                <small>Find customers and places to sell</small>
              </button>
              <button type="button" className="choice__btn" aria-pressed={mode === 'idea'} onClick={() => setMode('idea')}>
                <span>I have an idea</span>
                <small>See if it can work before you spend</small>
              </button>
            </div>
            <p className="small" style={{ fontSize: 13 }}>
              No sign-up needed.
            </p>
          </div>
          {mode === 'running' ? (
            <BusinessSetup />
          ) : (
            <IdeaForm
              initial={profile?.stage === 'idea' ? { idea: profile.name, area: profile.area } : undefined}
              onSubmit={({ idea, area, details }) => {
                saveProfile({ name: idea, kind: '', area, details, stage: 'idea', link: '' })
                startIdeaTest({ name: idea, area, details })
                navigate(paths.run('feasibility'))
              }}
            />
          )}
        </div>
      </main>

      <section id="how" className="welcome__band">
        <div className="welcome__inner stack" style={{ gap: 24 }}>
          <h2 className="h2" style={{ fontSize: 26 }}>
            Three things Clarity does for you
          </h2>
          <div className="grid-cards" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 16 }}>
            {[
              ['Find events', 'Markets, fairs and pop-ups in the next 90 days, ranked by fit, plus a first email to the organizer that you send yourself.'],
              ['Size up competitors', "Who's nearby, what they charge, and the gaps you could fill."],
              ['Test an idea', 'A plain verdict, real costs and permit rules, then a one-page plan.'],
            ].map(([title, text]) => (
              <div key={title} className="card" style={{ padding: 20, borderRadius: 16, display: 'flex', flexDirection: 'column', gap: 8 }}>
                <span style={{ fontWeight: 600, fontSize: 16 }}>{title}</span>
                <span style={{ fontSize: 14, lineHeight: 1.5, color: 'var(--muted)' }}>{text}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="sources" className="welcome__inner welcome__promises">
        <div>
          <span className="src" style={{ margin: '2px 0 0' }} aria-hidden="true">
            1
          </span>
          <span>
            <b>Every fact links to its source.</b> If a page doesn't say it, we say "not found".
          </span>
        </div>
        <div>
          <span className="legend__swatch" style={{ flex: 'none', marginTop: 2, width: 18, height: 18 }} aria-hidden="true" />
          <span>
            <b>Advice looks different from facts</b>, so you always know which is which.
          </span>
        </div>
        <div>
          <span style={{ flex: 'none', marginTop: 2, display: 'flex' }}>
            <MailIcon />
          </span>
          <span>
            <b>Nothing is sent for you.</b> Clarity drafts; you decide what goes out.
          </span>
        </div>
      </section>
    </div>
  )
}

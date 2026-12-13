// The page frame: 260px sidebar (logo, profile card, job links, Saved results) and fluid content up to 1040px.
// The business path and the idea path order the jobs differently (Home.dc.html / HomeIdea.dc.html).
// At phone width the sidebar stacks above the content.
import type { ReactNode } from 'react'
import { Link, Outlet, useLocation } from 'react-router'
import { paths } from '../routes'
import { useProfile } from '../state/profile'
import { LogoMark } from './Icons'

interface NavItem {
  label: string
  to: string
  match: string[] // path prefixes that mark this item as the current page
}

const home: NavItem = { label: 'Home', to: paths.home, match: [paths.home] }
const events: NavItem = { label: 'Find events', to: paths.events, match: [paths.events, '/run/events'] }
const competitors: NavItem = {
  label: 'Size up competitors',
  to: paths.competitors,
  match: [paths.competitors, '/run/competitors'],
}
const saved: NavItem = { label: 'Saved results', to: paths.saved, match: [paths.saved] }
const idea = (label: string): NavItem => ({ label, to: paths.idea, match: [paths.idea, paths.plan, '/run/feasibility'] })

const NAV = {
  running: [home, events, competitors, idea('Test an idea'), saved],
  idea: [home, idea('Test my idea'), competitors, events, saved],
}

export function Sidebar() {
  const profile = useProfile()
  const { pathname } = useLocation()
  const isIdea = profile?.stage === 'idea'
  const items = isIdea ? NAV.idea : NAV.running
  const meta = profile ? [profile.kind, profile.area].filter(Boolean).join(' · ') : 'Tell Clarity about your business'

  return (
    <aside className="sidebar">
      <Link to={profile ? paths.home : paths.welcome} className="logo" aria-label="Clarity, home">
        <LogoMark />
        <span aria-hidden="true">Clarity</span>
      </Link>
      <Link to={paths.welcome} className="profile-card" aria-label={`Edit profile: ${profile?.name ?? 'not set up yet'}`}>
        <span className="profile-card__name">{profile ? (isIdea ? 'Your idea' : profile.name) : 'Set up your profile'}</span>
        <span className="profile-card__meta">{meta}</span>
      </Link>
      <nav className="nav" aria-label="Jobs">
        {items.map((item) => {
          const current = item.match.some((m) => pathname === m || pathname.startsWith(m + '/'))
          return (
            <Link key={item.label} to={item.to} aria-current={current ? 'page' : undefined}>
              {item.label}
            </Link>
          )
        })}
      </nav>
    </aside>
  )
}

/** The layout route: sidebar + <main>. Pages render inside <Page>. */
export function AppShell() {
  return (
    <div className="shell">
      <Sidebar />
      <main className="main" id="main">
        <Outlet />
      </main>
    </div>
  )
}

/** The content column (max 1040px). gap: space between sections, 24 by default. */
export function Page({ children, gap = 24 }: { children: ReactNode; gap?: number }) {
  return (
    <div className="page" style={{ gap }}>
      {children}
    </div>
  )
}

/** A page's title row: h1 + optional muted line on the left, anything (buttons, legend) on the right. */
export function PageHeader({ title, lede, aside, xl }: { title: ReactNode; lede?: ReactNode; aside?: ReactNode; xl?: boolean }) {
  return (
    <header className="page-head">
      <div className="page-head__text">
        <h1 className={xl ? 'h1 h1--xl' : 'h1'}>{title}</h1>
        {lede && <p className="lede">{lede}</p>}
      </div>
      {aside}
    </header>
  )
}

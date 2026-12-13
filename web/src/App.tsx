// Routes. To add a page: add its path to routes.ts, its component under pages/, and a <Route> here.
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import { AppShell } from './components/AppShell'
import { CompetitorsPage } from './pages/competitors/CompetitorsPage'
import { EventsPage } from './pages/events/EventsPage'
import { Home } from './pages/Home'
import { IdeaPage } from './pages/idea/IdeaPage'
import { PlanPage } from './pages/plan/PlanPage'
import { Welcome } from './pages/welcome/Welcome'
import { NotBuilt } from './pages/NotBuilt'
import { Running } from './pages/Running'
import { paths } from './routes'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Welcome is a landing page with its own header, so it sits outside the app shell. */}
        <Route path={paths.welcome} element={<Welcome />} />
        <Route element={<AppShell />}>
          <Route path={paths.home} element={<Home />} />
          <Route path={paths.events} element={<EventsPage />} />
          <Route path="/events/:id" element={<EventsPage />} />
          <Route path="/run/:job" element={<Running />} />
          <Route path={paths.competitors} element={<CompetitorsPage />} />
          <Route path="/competitors/:id" element={<CompetitorsPage />} />
          <Route path={paths.idea} element={<IdeaPage />} />
          <Route path="/idea/:id" element={<IdeaPage />} />
          <Route path={paths.plan} element={<PlanPage />} />
          <Route path="/plan/:id" element={<PlanPage />} />
          <Route path={paths.saved} element={<NotBuilt title="Saved results" design="(not designed yet)" />} />
          <Route path="*" element={<Navigate to={paths.welcome} replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

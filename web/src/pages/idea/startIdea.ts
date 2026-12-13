// Starting an idea test: shared by Welcome, Home and the idea test's start page.
import type { Business } from '../../api/types'
import { startRun } from '../../state/run'

export function startIdeaTest(business: Omit<Business, 'stage'>) {
  void startRun('feasibility', { business: { ...business, stage: 'idea', link: business.link ?? '' } })
}

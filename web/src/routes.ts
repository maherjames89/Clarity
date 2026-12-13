// Every page's path in one place. Link with these, never with string literals.
import type { JobName } from './api/types'

export const paths = {
  welcome: '/',
  home: '/home',
  events: '/events', // newest events result, or the start form when there is none
  eventsResult: (id: string) => `/events/${id}`,
  run: (job: JobName) => `/run/${job}`, // the live-run page for a job
  competitors: '/competitors', // newest competitors result, or the start form when there is none
  competitorsResult: (id: string) => `/competitors/${id}`,
  idea: '/idea', // newest idea test result, or the start form when there is none
  ideaResult: (id: string) => `/idea/${id}`,
  plan: '/plan', // one-page business plan from the newest idea test
  planFor: (id: string) => `/plan/${id}`, // ...or from the idea test with this id
  saved: '/saved',
} as const

/** Where each job's results page lives, for the live-run page to go to when a run finishes. */
export const resultPath: Record<JobName, (id: string) => string> = {
  events: paths.eventsResult,
  competitors: paths.competitorsResult,
  feasibility: paths.ideaResult,
  outreach: () => paths.events, // outreach is a popup on the events page, never a page of its own
}

// Saved results: every finished run, newest first, kept in the browser (there are no accounts).
// Only finished runs are saved; a stopped run saves nothing.
import type { Business, JobName, ReportByJob } from '../api/types'
import { createStore, useStore } from './store'

const MAX_SAVED = 30

export interface SavedResult<J extends JobName = JobName> {
  id: string
  job: J
  createdAt: string // ISO time
  business: Business
  extra: string // what the owner typed for this run
  answer: string
  report: ReportByJob[J]
  /** For an outreach draft: which saved result and event it was drafted from. */
  about?: { resultId: string; eventUrl: string; eventName: string }
}

export const savedStore = createStore<SavedResult[]>([], 'clarity.saved')

export function useSaved() {
  return useStore(savedStore)
}

export function saveResult<J extends JobName>(result: Omit<SavedResult<J>, 'id' | 'createdAt'>): SavedResult<J> {
  const saved = { ...result, id: crypto.randomUUID(), createdAt: new Date().toISOString() } as SavedResult<J>
  savedStore.set((all) => [saved as SavedResult, ...all].slice(0, MAX_SAVED))
  return saved
}

/** The newest saved result of a job, or one by id. */
export function findResult<J extends JobName>(all: SavedResult[], job: J, id?: string): SavedResult<J> | undefined {
  return all.find((r) => r.job === job && (!id || r.id === id)) as SavedResult<J> | undefined
}

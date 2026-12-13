// The one page-level run at a time (events, competitors, idea test). It lives outside any page, so the owner
// can leave the live-run page and the search keeps going. Stopping aborts the request; nothing is saved.
import { Cancelled, runJob } from '../api/client'
import type { Business, JobInput, JobName } from '../api/types'
import { emptyProgress, nextProgress, type Progress } from './progress'
import { saveResult } from './saved'
import { createStore, useStore } from './store'

export type RunStatus = 'running' | 'stopped' | 'failed' | 'done'

export interface ActiveRun {
  job: JobName
  input: JobInput & { business: Business }
  status: RunStatus
  progress: Progress
  error?: string
  resultId?: string // set when done: the saved result to show
  noReport?: string // done, but Claude handed in no structured results; this is its answer
}

export const runStore = createStore<ActiveRun | null>(null)
let controller: AbortController | null = null

export function useRun() {
  return useStore(runStore)
}

/** Start a job (stopping any run already going). Resolves when it ends; read the outcome from runStore. */
export async function startRun(job: JobName, input: JobInput & { business: Business }) {
  controller?.abort()
  const mine = new AbortController()
  controller = mine
  runStore.set({ job, input, status: 'running', progress: emptyProgress })
  const update = (change: Partial<ActiveRun>) => {
    if (controller === mine) runStore.set((run) => (run ? { ...run, ...change } : run))
  }
  try {
    const result = await runJob(job, input, {
      signal: mine.signal,
      onEvent: (event) => {
        const run = runStore.get()
        if (controller === mine && run) update({ progress: nextProgress(run.progress, event) })
      },
    })
    if (!result.report) {
      update({ status: 'done', noReport: result.answer })
      return
    }
    const saved = saveResult({
      job,
      business: input.business,
      extra: input.extra ?? '',
      answer: result.answer,
      report: result.report,
    })
    update({ status: 'done', resultId: saved.id })
  } catch (error) {
    if (error instanceof Cancelled) update({ status: 'stopped' })
    else update({ status: 'failed', error: error instanceof Error ? error.message : String(error) })
  } finally {
    if (controller === mine) controller = null
  }
}

/** Stop the run. The server cancels when the connection closes; nothing half-finished is saved. */
export function stopRun() {
  controller?.abort()
}

export function clearRun() {
  stopRun()
  runStore.set(null)
}

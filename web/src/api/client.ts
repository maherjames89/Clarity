// The Clarity API client. Every long call streams JSON lines: progress events, then one result or error.
// Pass an AbortSignal to cancel: closing the connection stops the run on the server, and nothing is saved.
import { mockStream } from './mock'
import type {
  Business,
  ChatResult,
  ChatTurn,
  FeasibilityReport,
  JobInfo,
  JobInput,
  JobName,
  JobResult,
  PlanResult,
  ProfileResult,
  ProgressEvent,
  ReportByJob,
  StreamLine,
} from './types'

/** VITE_MOCK=1 replays recorded runs from ./mock.ts instead of calling the API (no keys or credits needed). */
export const USE_MOCK = import.meta.env.VITE_MOCK === '1'

export class ApiError extends Error {}

/** Thrown when the caller aborted the run. Treat it as "stopped", not as a failure. */
export class Cancelled extends Error {
  constructor() {
    super('Stopped')
  }
}

export interface StreamOptions {
  signal?: AbortSignal
  onEvent?: (event: ProgressEvent) => void
}

/** POST body to path and read the JSON-lines stream. Resolves with the result's data. */
export async function streamPost<R>(path: string, body: unknown, { signal, onEvent }: StreamOptions = {}): Promise<R> {
  if (USE_MOCK) return mockStream<R>(path, body, { signal, onEvent })
  let response: Response
  try {
    response = await fetch(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal,
    })
  } catch (error) {
    if (signal?.aborted) throw new Cancelled()
    throw new ApiError("Couldn't reach Clarity. Check that the API is running, then try again.", { cause: error })
  }
  if (!response.ok || !response.body) {
    throw new ApiError(await errorMessage(response))
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  try {
    while (true) {
      const { done, value } = await reader.read()
      buffer += decoder.decode(value, { stream: !done })
      const lines = buffer.split('\n')
      buffer = done ? '' : (lines.pop() ?? '')
      for (const line of lines) {
        if (!line.trim()) continue
        const event = JSON.parse(line) as StreamLine<R>
        if (event.type === 'result') return event.data
        if (event.type === 'error') throw new ApiError(event.data)
        onEvent?.(event)
      }
      if (done) break
    }
  } catch (error) {
    if (signal?.aborted) throw new Cancelled()
    throw error
  } finally {
    reader.releaseLock()
  }
  if (signal?.aborted) throw new Cancelled()
  throw new ApiError('The run ended without a result. Try again.')
}

async function errorMessage(response: Response) {
  try {
    const body = await response.json()
    if (typeof body.detail === 'string') return body.detail
    if (Array.isArray(body.detail)) return 'Some details are missing or too long. Check the form and try again.'
  } catch {
    // not JSON
  }
  return `Clarity's server answered ${response.status}. Try again in a moment.`
}

// ---------- Endpoints ----------

export async function getJobs(): Promise<JobInfo[]> {
  const response = await fetch('/api/jobs')
  if (!response.ok) throw new ApiError(await errorMessage(response))
  return response.json()
}

/** Start a job and stream its progress. Resolves with the answer and the typed report. */
export function runJob<J extends JobName>(name: J, input: JobInput, options?: StreamOptions) {
  return streamPost<JobResult<ReportByJob[J]>>(`/api/jobs/${name}`, input, options)
}

/** Read a business from its website or Google Maps link, for the owner to check. */
export function readProfile(link: string, options?: StreamOptions) {
  return streamPost<ProfileResult>('/api/profile', { link }, options)
}

/** Write the one-page business plan (markdown) from a feasibility report. */
export function writePlan(business: Business, report: FeasibilityReport, options?: StreamOptions) {
  return streamPost<PlanResult>('/api/plan', { business, report }, options)
}

/** A follow-up question about the feasibility results and the plan. */
export function askFollowUp(
  input: { business: Business; report: FeasibilityReport; question: string; history?: ChatTurn[]; plan?: string },
  options?: StreamOptions,
) {
  return streamPost<ChatResult>('/api/chat', input, options)
}

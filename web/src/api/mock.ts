// Dev-only stand-in for the API, on when VITE_MOCK=1 (npm run dev:mock). It replays recorded runs from
// mock-data.json with short delays, so screens can be built without API keys or credits.
// The four jobs and the plan are recorded runs; profile and chat are hand-made (see the notes in mock-data.json).
import type { StreamOptions } from './client'
import type { StreamLine } from './types'

const STEP_MS = 220

export async function mockStream<R>(path: string, _body: unknown, { signal, onEvent }: StreamOptions): Promise<R> {
  const { ApiError, Cancelled } = await import('./client')
  const data = (await import('./mock-data.json')).default as unknown as Record<string, StreamLine<R>[]>
  const name = path.replace('/api/jobs/', '')
  const lines = data[name]
  if (!Array.isArray(lines)) throw new ApiError(`Mock mode has no recorded run for ${path}.`)
  for (const line of lines) {
    await new Promise((resolve) => setTimeout(resolve, STEP_MS))
    if (signal?.aborted) throw new Cancelled()
    if (line.type === 'result') return structuredClone(line.data)
    if (line.type === 'error') throw new ApiError(line.data)
    onEvent?.(line)
  }
  throw new ApiError('The recorded run has no result.')
}

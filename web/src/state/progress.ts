// Turns the stream's progress events into what a screen shows: rounds of searching, the current search in
// plain words, and the pages read so far. Shared by the live-run page and the email popup.
import type { PageResult, ProgressEvent } from '../api/types'

export interface Progress {
  rounds: number // finished replies that led to searches; one per round
  searching: string[] // labels of searches started but not done
  lastLabel: string // the latest search, in plain words
  pages: PageResult[] // every page read so far, unique by URL
  reportReady: boolean // results are in; the job is doing its last checks (e.g. photos)
}

export const emptyProgress: Progress = { rounds: 0, searching: [], lastLabel: '', pages: [], reportReady: false }

export function nextProgress(state: Progress, event: ProgressEvent): Progress {
  switch (event.type) {
    case 'note':
      return { ...state, rounds: state.rounds + 1 }
    case 'search_start':
      return { ...state, searching: [...state.searching, event.data], lastLabel: plainLabel(event.data) }
    case 'search_done': {
      const index = state.searching.indexOf(event.data.query)
      const searching = index < 0 ? state.searching : state.searching.filter((_, i) => i !== index)
      const known = new Set(state.pages.map((p) => p.url))
      const fresh = event.data.results.filter((p) => p.url && !known.has(p.url) && known.add(p.url))
      return { ...state, searching, pages: [...state.pages, ...fresh] }
    }
    case 'report':
      return { ...state, reportReady: true, searching: [] }
    default:
      return state
  }
}

/** "Ballard markets  [instagram.com]" -> "Ballard markets on instagram.com"; "Read page: https://x.org/a" -> "Reading x.org/a". */
export function plainLabel(label: string): string {
  const sites = label.match(/^(.*?)\s+\[(.+)\]$/)
  if (sites) return `${sites[1]} on ${sites[2]}`
  if (label.startsWith('Read page: ')) return `Reading ${shortUrl(label.slice(11))}`
  if (label.startsWith('Organizer posts: ')) return `Organizer posts: ${label.slice(17)}`
  return label
}

/** "https://www.example.org/vendors/" -> "example.org/vendors" */
export function shortUrl(url: string): string {
  try {
    const u = new URL(url)
    const path = u.pathname.replace(/\/$/, '')
    return u.hostname.replace(/^www\./, '') + (path.length > 28 ? path.slice(0, 27) + '…' : path)
  } catch {
    return url
  }
}

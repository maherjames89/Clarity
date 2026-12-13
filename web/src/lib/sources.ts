// Helpers for facts and sources. Components live in components/Facts.tsx.

const MISSING = /^(|not found|not published|not given|unknown|n\/a|none)\.?$/i

/** True for "", "not found", "Not published", "not given"... the backend's ways of saying "no source says". */
export function isMissing(value: string | null | undefined): boolean {
  return value == null || MISSING.test(value.trim())
}

/** Numbers sources in the order they are first used on a page, so every chip for one URL shows one number. */
export class SourceIndex {
  private urls: string[] = []
  /** The chip number for url (1-based), or 0 when there is no usable url. */
  number(url: string | null | undefined): number {
    if (!url || isMissing(url) || !/^https?:\/\//.test(url)) return 0
    const at = this.urls.indexOf(url)
    if (at >= 0) return at + 1
    this.urls.push(url)
    return this.urls.length
  }
  list(): { n: number; url: string }[] {
    return this.urls.map((url, i) => ({ n: i + 1, url }))
  }
}

// Small text helpers shared by result pages.

/** "$4.50" for 4.5, "$5.00" for 5. Prices always show cents. */
export function money(value: number): string {
  return value.toLocaleString('en-US', { style: 'currency', currency: 'USD', minimumFractionDigits: 2 })
}

/** Clip long text (an idea can be 2000 characters) for a title. */
export function clip(text: string, max = 70): string {
  const t = text.trim().replace(/\s+/g, ' ')
  return t.length > max ? t.slice(0, max - 1).trimEnd() + '…' : t
}

export function shortDate(iso: string): string {
  return new Date(iso).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

export function plural(n: number, word: string) {
  return `${n} ${word}${n === 1 ? '' : 's'}`
}

/** Every distinct [placeholder] in a text (not link text), in order of first use. */
export function placeholders(text: string): string[] {
  const found = new Set<string>()
  for (const m of text.matchAll(/\[([^\]]+)\](?!\()/g)) found.add(m[1])
  return [...found]
}

import type { WorkspaceLanguage } from '../api/types'

/** Languages a concept can still get an entry in, in column order. */
export function availableLanguages(
  configured: WorkspaceLanguage[],
  taken: Iterable<string>,
): WorkspaceLanguage[] {
  const used = new Set(taken)
  return configured.filter((language) => !used.has(language.code))
}

/** Term-list columns: the configured languages in their order, plus any code
 *  that appears in the data or a filter but is no longer configured, so
 *  nothing on the page is hidden. */
export function columnCodes(configured: WorkspaceLanguage[], seen: Iterable<string>): string[] {
  const codes = configured.map((language) => language.code)
  const extra = [...new Set(seen)].filter((code) => !codes.includes(code)).sort()
  return [...codes, ...extra]
}

/** Move the item at `index` one place up; the first stays where it is. */
export function moveUp<T>(items: T[], index: number): T[] {
  if (index <= 0 || index >= items.length) return items
  const next = [...items]
  ;[next[index - 1], next[index]] = [next[index], next[index - 1]]
  return next
}

/** A two-letter, lower-case code; the server checks it against ISO 639-1. */
export function normaliseCode(input: string): string {
  return input.trim().toLowerCase()
}

/** A language's name in the reader's locale, e.g. "Deutsch" or "German";
 *  falls back to the stored name where the browser knows none. */
export function languageLabel(language: WorkspaceLanguage, locale: string): string {
  try {
    const name = new Intl.DisplayNames([locale], { type: 'language' }).of(language.code)
    if (name && name !== language.code) return name
  } catch {
    // An unknown locale or code: use the stored name.
  }
  return language.name || language.code
}

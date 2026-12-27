/** How the term list is ordered, as kept in the address. → D12
 *
 *  Without parameters the list shows the latest change first. A language
 *  column sorts alphabetically by that language.
 */

export const SORT_PARAMS = ['sort', 'sort_language', 'order'] as const

export type Direction = 'ascending' | 'descending'

/** Which way a language column is sorted, or null if it is not. */
export function columnDirection(params: URLSearchParams, code: string): Direction | null {
  if (params.get('sort') !== 'term' || params.get('sort_language') !== code) return null
  return params.get('order') === 'desc' ? 'descending' : 'ascending'
}

/** The parameters after a click on a column heading: A–Z, then Z–A, then
 *  back to the latest change first. */
export function nextSort(params: URLSearchParams, code: string): Record<string, string | null> {
  const current = columnDirection(params, code)
  if (current === null) return { sort: 'term', sort_language: code, order: null }
  if (current === 'ascending') return { sort: 'term', sort_language: code, order: 'desc' }
  return { sort: null, sort_language: null, order: null }
}

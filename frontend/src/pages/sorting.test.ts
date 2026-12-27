import { describe, expect, it } from 'vitest'

import { columnDirection, nextSort } from './sorting'

function click(params: URLSearchParams, code: string): URLSearchParams {
  const next = new URLSearchParams(params)
  for (const [key, value] of Object.entries(nextSort(params, code))) {
    if (value === null) next.delete(key)
    else next.set(key, value)
  }
  return next
}

describe('sorting by a language column', () => {
  it('goes A–Z, Z–A, and back to the default', () => {
    const first = click(new URLSearchParams('query=mahl'), 'de')
    expect(columnDirection(first, 'de')).toBe('ascending')

    const second = click(first, 'de')
    expect(columnDirection(second, 'de')).toBe('descending')

    expect(click(second, 'de').toString()).toBe('query=mahl')
  })

  it('starts at A–Z again on another column', () => {
    const params = click(new URLSearchParams('sort=term&sort_language=de&order=desc'), 'en')

    expect(columnDirection(params, 'en')).toBe('ascending')
    expect(columnDirection(params, 'de')).toBeNull()
  })

  it('marks no column by default', () => {
    expect(columnDirection(new URLSearchParams(), 'de')).toBeNull()
  })
})

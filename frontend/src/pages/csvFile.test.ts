import { describe, expect, it } from 'vitest'

import { en } from '../i18n/strings'
import type { Finding } from '../api/types'
import { toSegments } from './checkSegments'
import { decodeCsv, targetGroups } from './csvFile'

describe('decodeCsv', () => {
  it('reads UTF-8', () => {
    expect(decodeCsv(new TextEncoder().encode('Mühle'))).toBe('Mühle')
  })

  it('falls back to what Excel writes on Windows', () => {
    expect(decodeCsv(new Uint8Array([0x4d, 0xfc, 0x68, 0x6c, 0x65, 0x80]))).toBe('Mühle€')
  })

  it('reads UTF-16 with a byte order mark', () => {
    expect(decodeCsv(new Uint8Array([0xff, 0xfe, 0xfc, 0x00]))).toBe('ü')
  })
})

describe('targetGroups', () => {
  it('offers every field once per language and once for the row', () => {
    const groups = targetGroups([{ code: 'de', name: 'German', position: 0 }], 'en', en)
    const values = groups.flatMap((group) => group.options.map((option) => option.value))
    expect(values).toContain('term.de')
    expect(values).toContain('term')
    expect(values).toContain('concept')
    expect(new Set(values).size).toBe(values.length)
  })
})

describe('toSegments', () => {
  const finding = (start: number, end: number) => ({ start, end }) as Finding

  it('cuts the text at the findings', () => {
    const found = finding(4, 11)
    expect(toSegments('Der Malgrad.', [found])).toEqual([
      { text: 'Der ', finding: null },
      { text: 'Malgrad', finding: found },
      { text: '.', finding: null },
    ])
  })

  it('counts an emoji as one character, as the backend does', () => {
    expect(toSegments('☕🫘 ab', [finding(3, 5)])[1].text).toBe('ab')
  })

  it('leaves a clean text whole', () => {
    expect(toSegments('Gut', [])).toEqual([{ text: 'Gut', finding: null }])
  })
})

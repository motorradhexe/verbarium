import { describe, expect, it } from 'vitest'

import type { WorkspaceLanguage } from '../api/types'
import {
  availableLanguages,
  columnCodes,
  languageLabel,
  moveUp,
  normaliseCode,
} from './languages'

const configured: WorkspaceLanguage[] = [
  { code: 'de', name: 'German', position: 0 },
  { code: 'en', name: 'English', position: 1 },
  { code: 'fr', name: 'French', position: 2 },
]

describe('availableLanguages', () => {
  it('leaves out the languages a concept already has, keeping the order', () => {
    expect(availableLanguages(configured, ['en']).map((l) => l.code)).toEqual(['de', 'fr'])
  })

  it('offers nothing once every language is there', () => {
    expect(availableLanguages(configured, ['de', 'en', 'fr'])).toEqual([])
  })
})

describe('columnCodes', () => {
  it('keeps the configured order, including languages without entries', () => {
    expect(columnCodes(configured, ['en'])).toEqual(['de', 'en', 'fr'])
  })

  it('appends codes that are in the data but no longer configured', () => {
    expect(columnCodes(configured, ['it', 'de', 'es'])).toEqual(['de', 'en', 'fr', 'es', 'it'])
  })
})

describe('moveUp', () => {
  it('swaps with the previous item', () => {
    expect(moveUp(['a', 'b', 'c'], 2)).toEqual(['a', 'c', 'b'])
  })

  it('leaves the first item and out-of-range indexes alone', () => {
    const items = ['a', 'b']
    expect(moveUp(items, 0)).toBe(items)
    expect(moveUp(items, 5)).toBe(items)
  })
})

describe('normaliseCode', () => {
  it('trims and lower-cases', () => {
    expect(normaliseCode(' FR ')).toBe('fr')
  })
})

describe('languageLabel', () => {
  it("names the language in the reader's locale", () => {
    expect(languageLabel({ code: 'de', name: 'German', position: 0 }, 'de')).toBe('Deutsch')
    expect(languageLabel({ code: 'de', name: 'German', position: 0 }, 'en')).toBe('German')
  })
})

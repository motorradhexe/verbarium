import { describe, expect, it } from 'vitest'

import type { Designation } from '../api/types'
import { byUsage, checkDesignations, emptyDesignation, fromStored, toPayload } from './designations'

const named = (text: string, usage_status: Designation['usage_status']) => ({
  ...emptyDesignation(usage_status),
  text,
})

describe('checking designations', () => {
  it('accepts one preferred designation', () => {
    expect(checkDesignations([named('Mahlgrad', 'preferred'), named('Körnung', 'forbidden')])).toBe(
      null,
    )
  })

  it('needs exactly one preferred', () => {
    expect(checkDesignations([named('Mahlgrad', 'admitted')])).toBe('noPreferred')
    expect(
      checkDesignations([named('Mahlgrad', 'preferred'), named('Feinheit', 'preferred')]),
    ).toBe('severalPreferred')
  })

  it('refuses blanks and duplicates, ignoring case and spacing', () => {
    expect(checkDesignations([named('Mahlgrad', 'preferred'), named('  ', 'admitted')])).toBe(
      'blank',
    )
    expect(
      checkDesignations([named('Mahlgrad', 'preferred'), named(' mahlgrad ', 'forbidden')]),
    ).toBe('duplicate')
  })
})

describe('preparing the payload', () => {
  it('trims and sends empty optional text as null', () => {
    const [item] = toPayload([{ ...named(' Mahlgrad ', 'preferred'), usage_note: '  ', source: '' }])
    expect(item.text).toBe('Mahlgrad')
    expect(item.usage_note).toBeNull()
    expect(item.source).toBeNull()
  })

  it('drops the ids of stored designations', () => {
    const stored: Designation = { id: 'x', ...named('Mahlgrad', 'preferred') }
    expect(fromStored([stored])[0]).not.toHaveProperty('id')
  })
})

describe('grouping for display', () => {
  it('sorts designations by how they may be used', () => {
    const items: Designation[] = [
      { id: '1', ...named('Körnung', 'forbidden') },
      { id: '2', ...named('Mahlgrad', 'preferred') },
      { id: '3', ...named('Feinheit', 'admitted') },
    ]
    const groups = byUsage(items)
    expect(groups.preferred.map((item) => item.text)).toEqual(['Mahlgrad'])
    expect(groups.admitted.map((item) => item.text)).toEqual(['Feinheit'])
    expect(groups.forbidden.map((item) => item.text)).toEqual(['Körnung'])
  })
})

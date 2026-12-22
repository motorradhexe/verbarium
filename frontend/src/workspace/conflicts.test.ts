import { describe, expect, it } from 'vitest'

import { ApiError } from '../api/client'
import { de } from '../i18n/strings'
import { localiseConflict } from './conflicts'

describe('localiseConflict', () => {
  it('names the language and the number of entries', () => {
    const error = new ApiError(409, 'Language de is used by 2 entries and cannot be removed')
    expect(localiseConflict(error, de.admin)).toBe(
      'Die Sprache DE kann nicht entfernt werden, weil es noch Einträge in ihr gibt (Anzahl: 2).',
    )
  })

  it('rewords a domain that is still in use', () => {
    const error = new ApiError(409, '1 concept is filed under this domain; remove it from them first')
    expect(localiseConflict(error, de.admin)).toContain('(Anzahl: 1)')
  })

  it('passes other errors through', () => {
    const error = new ApiError(403, 'requires the admin role')
    expect(localiseConflict(error, de.admin)).toBe(error)
  })
})

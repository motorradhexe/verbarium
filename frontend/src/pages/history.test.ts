import { describe, expect, it } from 'vitest'

import { de } from '../i18n/strings'
import { UnsavedForms } from '../unsaved'
import { changePhrase, changeValue, fieldLabel, localiseDesignations } from './history'

const change = (field: string, new_value: string | null) => ({
  id: '1',
  field,
  old_value: null,
  new_value,
  changed_by_id: 'u',
  changed_by_name: 'Eddi',
  changed_at: '',
})

describe('localiseDesignations', () => {
  it('translates usage status and grammar', () => {
    expect(
      localiseDesignations('Mahlgrad (preferred, noun, masculine); Malgrad (forbidden)', de),
    ).toBe('Mahlgrad (Bevorzugt, Substantiv, maskulin); Malgrad (Verboten)')
  })

  it('leaves the term, its brackets, and the note alone', () => {
    const note = 'Mühle (other) (admitted, noun, note: "a noun (preferred)")'
    expect(localiseDesignations(note, de)).toBe(
      'Mühle (other) (Zulässig, Substantiv, note: "a noun (Bevorzugt)")',
    )
  })
})

describe('changes', () => {
  it('names fields and statuses in the reader’s language', () => {
    expect(fieldLabel('context_example', de)).toBe('Verwendungsbeispiel')
    expect(changeValue('status', 'in_review', de)).toBe('In Prüfung')
    expect(changeValue('definition', 'draft', de)).toBe('draft')
    expect(changeValue('definition', null, de)).toBe('—')
  })

  it('does not show account ids', () => {
    expect(changePhrase(change('assignee_id', 'a-uuid'), de)).toBe(de.workflow.assigned)
    expect(changePhrase(change('assignee_id', null), de)).toBe(de.workflow.released)
    expect(changePhrase(change('definition', 'x'), de)).toBeNull()
  })
})

describe('UnsavedForms', () => {
  it('warns until the last open form is clean', () => {
    const forms = new UnsavedForms()
    forms.set('a', true)
    forms.set('b', true)
    forms.set('a', false)
    expect(forms.any).toBe(true)
    forms.set('b', false)
    expect(forms.any).toBe(false)
  })
})

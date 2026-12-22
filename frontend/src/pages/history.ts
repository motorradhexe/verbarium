import type { ChangeHistoryEntry } from '../api/types'
import type { Translations } from '../i18n'

function lookup(labels: Record<string, string>, value: string): string {
  return labels[value] ?? value
}

/** The backend stores designations as `Mahlgrad (preferred, noun)`. The words
 *  in brackets are codes; only a bracket that opens with a usage status is
 *  one of its own, so brackets in a term stay as they are. */
export function localiseDesignations(value: string, t: Translations): string {
  const d = t.designation
  const details: Record<string, string> = {
    ...d.termTypes,
    ...d.partsOfSpeech,
    ...d.genders,
    ...d.numbers,
  }
  return value.replace(
    /\((preferred|admitted|deprecated|forbidden)((?:, [a-z_]+)*)(?=[),])/g,
    (_match, usage: string, rest: string) =>
      `(${lookup(d.status, usage)}${rest.replace(/[a-z_]+/g, (code) => lookup(details, code))}`,
  )
}

export function fieldLabel(field: string, t: Translations): string {
  const labels: Record<string, string> = {
    designations: t.designation.title,
    definition: t.entry.definition,
    context_example: t.entry.contextExample,
    source: t.entry.source,
    notes: t.entry.notes,
    status: t.list.status,
    assignee_id: t.entry.assignee,
  }
  return lookup(labels, field)
}

export function changeValue(field: string, value: string | null, t: Translations): string {
  if (value === null) return t.common.none
  if (field === 'status') return lookup(t.status, value)
  if (field === 'designations') return localiseDesignations(value, t)
  return value
}

/** Changes that are fully told by one phrase, without old and new value.
 *  An assignment is stored as account ids, which say nothing to a reader. */
export function changePhrase(change: ChangeHistoryEntry, t: Translations): string | null {
  if (change.field === 'created') return t.workflow.created
  if (change.field === 'assignee_id') {
    return change.new_value === null ? t.workflow.released : t.workflow.assigned
  }
  return null
}

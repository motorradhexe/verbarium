import type { Designation, DesignationFields, UsageStatus } from '../api/types'

/** Pure helpers for editing designations, apart from the component so the
 *  tests can reach them. → D20 */

export function emptyDesignation(usageStatus: UsageStatus = 'admitted'): DesignationFields {
  return {
    text: '',
    usage_status: usageStatus,
    usage_note: null,
    term_type: null,
    part_of_speech: null,
    gender: null,
    number: null,
    source: null,
  }
}

/** The editable fields of stored designations, without their ids. */
export function fromStored(items: Designation[]): DesignationFields[] {
  return items.map((item) => ({
    text: item.text,
    usage_status: item.usage_status,
    usage_note: item.usage_note,
    term_type: item.term_type,
    part_of_speech: item.part_of_speech,
    gender: item.gender,
    number: item.number,
    source: item.source,
  }))
}

export type DesignationProblem = 'noPreferred' | 'severalPreferred' | 'blank' | 'duplicate'

/** The same rules the backend applies, checked before sending so the form
 *  can say what is wrong in the user's language. */
export function checkDesignations(items: DesignationFields[]): DesignationProblem | null {
  if (items.some((item) => !item.text.trim())) return 'blank'

  const preferred = items.filter((item) => item.usage_status === 'preferred').length
  if (preferred === 0) return 'noPreferred'
  if (preferred > 1) return 'severalPreferred'

  const seen = new Set<string>()
  for (const item of items) {
    const key = item.text.trim().toLocaleLowerCase()
    if (seen.has(key)) return 'duplicate'
    seen.add(key)
  }
  return null
}

/** Trimmed, with empty optional text sent as null rather than "". */
export function toPayload(items: DesignationFields[]): DesignationFields[] {
  return items.map((item) => ({
    ...item,
    text: item.text.trim(),
    usage_note: item.usage_note?.trim() || null,
    source: item.source?.trim() || null,
  }))
}

/** Grouped for display: preferred first, forbidden last. */
export function byUsage(items: Designation[]): Record<UsageStatus, Designation[]> {
  const groups: Record<UsageStatus, Designation[]> = {
    preferred: [],
    admitted: [],
    deprecated: [],
    forbidden: [],
  }
  for (const item of items) groups[item.usage_status].push(item)
  return groups
}

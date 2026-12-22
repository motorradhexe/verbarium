import type { WorkspaceLanguage } from '../api/types'
import type { Translations } from '../i18n'
import { languageLabel } from '../workspace/languages'

/** The text of a CSV file, whatever saved it. Excel writes UTF-8 only when
 *  told to; its plain "CSV" is Windows-1252, its "Unicode text" UTF-16. */
export function decodeCsv(bytes: Uint8Array): string {
  if (bytes[0] === 0xff && bytes[1] === 0xfe) return new TextDecoder('utf-16le').decode(bytes)
  try {
    return new TextDecoder('utf-8', { fatal: true }).decode(bytes)
  } catch {
    return new TextDecoder('windows-1252').decode(bytes)
  }
}

export interface TargetGroup {
  label: string
  options: { value: string; label: string }[]
}

/** The fields a column can be mapped to. The same entry fields appear once
 *  without a language — for files with a language column — and once for each
 *  content language. */
export function targetGroups(
  languages: WorkspaceLanguage[],
  locale: string,
  t: Translations,
): TargetGroup[] {
  const d = t.designation
  const fields: [string, string][] = [
    ['term', t.entry.term],
    ['usage_status', d.usageStatus],
    ['usage_note', d.usageNote],
    ['admitted', d.groups.admitted],
    ['deprecated', d.groups.deprecated],
    ['forbidden', d.groups.forbidden],
    ['definition', t.entry.definition],
    ['context_example', t.entry.contextExample],
    ['source', t.entry.source],
    ['notes', t.entry.notes],
    ['term_type', d.termType],
    ['part_of_speech', d.partOfSpeech],
    ['gender', d.gender],
    ['number', d.number],
    ['designation_source', t.importCsv.designationSource],
  ]
  return [
    {
      label: t.importCsv.general,
      options: [
        { value: 'concept', label: t.importCsv.conceptKey },
        { value: 'domains', label: t.list.domains },
        { value: 'language', label: t.common.language },
      ],
    },
    ...languages.map((language) => ({
      label: languageLabel(language, locale),
      options: fields.map(([field, label]) => ({
        value: `${field}.${language.code}`,
        label: `${language.code.toUpperCase()} · ${label}`,
      })),
    })),
    {
      label: t.importCsv.rowLanguage,
      options: fields.map(([value, label]) => ({ value, label })),
    },
  ]
}

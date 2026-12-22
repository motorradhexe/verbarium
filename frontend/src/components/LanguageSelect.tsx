import type { WorkspaceLanguage } from '../api/types'
import { useI18n } from '../i18n'
import { languageLabel } from '../workspace/languages'

interface Props {
  value: string
  onChange: (code: string) => void
  languages: WorkspaceLanguage[]
  /** Offer an empty choice — for filters, where "any" is a valid answer. */
  allowEmpty?: boolean
  required?: boolean
}

/** A content language from the workspace's configured set. → D14 */
export function LanguageSelect({ value, onChange, languages, allowEmpty, required }: Props) {
  const { t, locale } = useI18n()
  return (
    <select
      value={value}
      required={required}
      className="select--language"
      onChange={(event) => onChange(event.target.value)}
    >
      {(allowEmpty || !value) && <option value="">{t.common.none}</option>}
      {languages.map((language) => (
        <option key={language.code} value={language.code}>
          {language.code.toUpperCase()} · {languageLabel(language, locale)}
        </option>
      ))}
    </select>
  )
}

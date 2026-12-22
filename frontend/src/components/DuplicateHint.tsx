import { useEffect, useState } from 'react'
import { Link } from 'react-router'

import { api } from '../api/client'
import type { SimilarDesignation } from '../api/types'
import { useI18n } from '../i18n'
import { StatusBadge } from './StatusBadge'

interface Props {
  /** The text being typed — usually the preferred designation. */
  text: string
  language?: string
  /** The entry being edited, so it does not warn about itself. */
  excludeTermId?: string
}

/** Existing entries that resemble what is being typed, including those still
 *  in review. Duplicates are the main data quality problem in a termbase, and
 *  the moment of typing is the cheapest one to catch them. → D12 */
export function DuplicateHint({ text, language, excludeTermId }: Props) {
  const { t } = useI18n()
  const trimmed = text.trim()
  // Matches remember what they were found for, so an answer to an earlier
  // text is never shown next to a later one.
  const key = `${trimmed}\u0000${language ?? ''}\u0000${excludeTermId ?? ''}`
  const [found, setFound] = useState<{ key: string; matches: SimilarDesignation[] }>({
    key: '',
    matches: [],
  })

  useEffect(() => {
    if (trimmed.length < 3) return
    let active = true
    // Wait for a pause in typing; one request per keystroke helps nobody.
    const timer = setTimeout(() => {
      api
        .similarTerms(trimmed, language || undefined, excludeTermId)
        .then((matches) => active && setFound({ key, matches }))
        .catch(() => active && setFound({ key, matches: [] }))
    }, 400)
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [key, trimmed, language, excludeTermId])

  const matches = found.key === key ? found.matches : []
  if (trimmed.length < 3 || matches.length === 0) return null

  return (
    <aside className="hint" aria-live="polite">
      <strong>{t.entry.similarTitle}</strong>
      <p className="muted small">{t.entry.similarHint}</p>
      <ul>
        {matches.map((match) => (
          <li key={match.term_entry_id}>
            <Link to={`/concepts/${match.concept_id}`}>
              {match.language_code.toUpperCase()} · {match.term}
            </Link>
            {match.matched !== match.term && (
              <span className={match.usage_status === 'forbidden' ? 'nogo' : 'muted'}>
                {' '}
                ({match.matched}, {t.designation.status[match.usage_status]})
              </span>
            )}{' '}
            <StatusBadge status={match.status} />
          </li>
        ))}
      </ul>
    </aside>
  )
}

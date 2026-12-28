import { useEffect, useState, type FormEvent } from 'react'

import { api } from '../api/client'
import type { Concept, ConceptListItem, Domain } from '../api/types'
import { useI18n } from '../i18n'
import { ErrorMessage } from './Feedback'

/** The first term of a list row, preferring the reader's locale. */
function rowTitle(item: ConceptListItem, locale: string): string | null {
  const cells = item.languages
  return cells[locale]?.term ?? Object.values(cells)[0]?.term ?? null
}

/** Ticks the domains a concept is filed under; saves with optimistic locking. */
export function DomainEditor({
  concept,
  onCancel,
  onSaved,
}: {
  concept: Concept
  onCancel: () => void
  onSaved: () => void
}) {
  const { t } = useI18n()
  const [domains, setDomains] = useState<Domain[]>([])
  // As in the entry editor: the version these ticks started from. → D4
  const [version] = useState(concept.version)
  const [chosen, setChosen] = useState(() => new Set(concept.domains.map((domain) => domain.id)))
  const [error, setError] = useState<unknown>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api.listDomains().then(setDomains, setError)
  }, [])

  function toggle(id: string) {
    setChosen((current) => {
      const next = new Set(current)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  async function save(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    try {
      await api.updateConcept(concept.id, version, [...chosen])
      onSaved()
    } catch (failure) {
      setError(failure)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="panel stack" onSubmit={save}>
      <strong>{t.concept.editDomains}</strong>
      {domains.length === 0 && <p className="muted small">{t.concept.noDomains}</p>}
      {domains.map((domain) => (
        <label key={domain.id} className="row">
          <input
            type="checkbox"
            checked={chosen.has(domain.id)}
            onChange={() => toggle(domain.id)}
          />
          {domain.name}
        </label>
      ))}
      <ErrorMessage error={error} />
      <div className="row">
        <button type="submit" className="button button--primary" disabled={busy}>
          {t.common.save}
        </button>
        <button type="button" className="button button--quiet" onClick={onCancel}>
          {t.common.cancel}
        </button>
      </div>
    </form>
  )
}

/** Retires a concept, optionally naming the concept that replaces it. → D17 */
export function RetireDialog({
  concept,
  onCancel,
  onDone,
}: {
  concept: Concept
  onCancel: () => void
  onDone: () => void
}) {
  const { t, locale } = useI18n()
  const [search, setSearch] = useState('')
  // Results remember the search they answer, so a slow answer to an earlier
  // search is never offered for a later one.
  const [found, setFound] = useState<{ query: string; items: ConceptListItem[] }>({
    query: '',
    items: [],
  })
  const [successor, setSuccessor] = useState<ConceptListItem | null>(null)
  const [error, setError] = useState<unknown>(null)
  const [busy, setBusy] = useState(false)

  const query = search.trim()

  useEffect(() => {
    if (query.length < 2) return
    let active = true
    const timer = setTimeout(() => {
      api
        .listConcepts({ query, lifecycle: 'active', limit: 8 })
        .then((page) => {
          if (active) {
            setFound({ query, items: page.items.filter((item) => item.id !== concept.id) })
          }
        })
        .catch((failure) => active && setError(failure))
    }, 250)
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [query, concept.id])

  async function retire(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    try {
      await api.deprecateConcept(concept.id, successor?.id ?? null)
      onDone()
    } catch (failure) {
      setError(failure)
    } finally {
      setBusy(false)
    }
  }

  const shown = query.length >= 2 && found.query === query ? found.items : []

  return (
    <form className="panel stack" onSubmit={retire} aria-label={t.concept.deprecate}>
      <strong>{t.concept.deprecate}</strong>
      <p className="muted small">{t.concept.deprecateIntro}</p>
      <p>
        <strong>{t.concept.successor}:</strong>{' '}
        {successor ? (rowTitle(successor, locale) ?? t.list.concept) : t.concept.successorNone}
        {successor && (
          <>
            {' '}
            <button
              type="button"
              className="button button--quiet"
              onClick={() => setSuccessor(null)}
            >
              {t.designation.remove}
            </button>
          </>
        )}
      </p>
      <label>
        <span>{t.concept.successorSearch}</span>
        <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} />
      </label>
      {shown.length > 0 && (
        <ul className="language-list">
          {shown.map((item) => (
            <li key={item.id} className="row">
              <span>{rowTitle(item, locale) ?? t.list.concept}</span>
              <button
                type="button"
                className="button button--quiet"
                onClick={() => setSuccessor(item)}
              >
                {t.concept.successorPick}
              </button>
            </li>
          ))}
        </ul>
      )}
      <ErrorMessage error={error} />
      <div className="row">
        <button type="submit" className="button button--primary" disabled={busy}>
          {t.concept.deprecate}
        </button>
        <button type="button" className="button button--quiet" onClick={onCancel}>
          {t.common.cancel}
        </button>
      </div>
    </form>
  )
}

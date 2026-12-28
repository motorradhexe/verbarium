import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router'

import { api, type ConceptFilters } from '../api/client'
import type { ConceptPage, Domain, TermStatus } from '../api/types'
import { useSession } from '../auth/SessionContext'
import { ErrorMessage, Loading } from '../components/Feedback'
import { LanguageSelect } from '../components/LanguageSelect'
import { Pager } from '../components/Pager'
import { LifecycleBadge, StatusBadge } from '../components/StatusBadge'
import { useI18n } from '../i18n'
import { columnCodes } from '../workspace/languages'
import { useWorkspace } from '../workspace/useWorkspace'
import { columnDirection, nextSort, SORT_PARAMS } from './sorting'

const PAGE_SIZE = 25
const STATUSES: TermStatus[] = ['draft', 'proposed', 'in_review', 'approved', 'rejected']

/** Filters live in the URL so a filtered view can be linked and survives a
 *  reload — the state a colleague is looking at is the state they can send. */
function filtersFromParams(params: URLSearchParams): ConceptFilters {
  return {
    query: params.get('query') ?? undefined,
    language: params.get('language') ?? undefined,
    missing_language: params.get('missing_language') ?? undefined,
    status: params.getAll('status'),
    domain_id: params.getAll('domain_id'),
    lifecycle: params.get('lifecycle') ?? undefined,
    created_by_id: params.get('created_by_id') ?? undefined,
    date_field: params.get('date_field') ?? undefined,
    date_from: params.get('date_from') ?? undefined,
    date_to: params.get('date_to') ?? undefined,
    sort: params.get('sort') ?? undefined,
    sort_language: params.get('sort_language') ?? undefined,
    order: params.get('order') ?? undefined,
    limit: PAGE_SIZE,
    offset: Number(params.get('offset') ?? 0),
  }
}

export function TermList() {
  const { t } = useI18n()
  const { user } = useSession()
  const [params, setParams] = useSearchParams()
  const [page, setPage] = useState<ConceptPage | null>(null)
  const [domains, setDomains] = useState<Domain[]>([])
  const [error, setError] = useState<unknown>(null)
  const [loading, setLoading] = useState(true)

  const filters = useMemo(() => filtersFromParams(params), [params])
  const workspace = useWorkspace()
  const offset = filters.offset ?? 0

  // Typing updates the URL only once the user pauses; without this every
  // keystroke would be a request and a history entry.
  const [searchDraft, setSearchDraft] = useState(filters.query ?? '')
  useEffect(() => {
    if ((filters.query ?? '') === searchDraft) return
    const timer = setTimeout(() => update({ query: searchDraft }), 300)
    return () => clearTimeout(timer)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchDraft])

  /** Every language that appears on this page, so the table has one column
   *  each. Driven by the data rather than a fixed pair, because the workspace
   *  chooses its languages. → D14 */
  const columns = useMemo(() => {
    const seen = new Set<string>()
    for (const item of page?.items ?? []) {
      for (const code of Object.keys(item.languages)) seen.add(code)
    }
    const requested = [filters.language, filters.missing_language].filter(Boolean) as string[]
    for (const code of requested) seen.add(code)
    return columnCodes(workspace?.languages ?? [], seen)
  }, [page, filters.language, filters.missing_language, workspace])

  useEffect(() => {
    api.listDomains().then(setDomains).catch(() => setDomains([]))
  }, [])

  // Only the latest request may fill the table; a slower answer to an
  // earlier search is dropped.
  const latest = useRef(0)

  const load = useCallback(async () => {
    const request = ++latest.current
    setLoading(true)
    setError(null)
    try {
      const result = await api.listConcepts(filters)
      if (request === latest.current) setPage(result)
    } catch (failure) {
      if (request === latest.current) setError(failure)
    } finally {
      if (request === latest.current) setLoading(false)
    }
  }, [filters])

  useEffect(() => {
    void load()
  }, [load])

  function update(changes: Record<string, string | string[] | null>) {
    const next = new URLSearchParams(params)
    for (const [key, value] of Object.entries(changes)) {
      next.delete(key)
      if (value === null || value === '') continue
      for (const item of Array.isArray(value) ? value : [value]) next.append(key, item)
    }
    // A filter change invalidates the page you were on — but paging itself
    // must keep the offset it just set.
    if (!('offset' in changes)) next.delete('offset')
    setParams(next)
  }

  const notFilters: string[] = ['offset', ...SORT_PARAMS]
  const hasFilters = [...params.keys()].some((key) => !notFilters.includes(key))
  const total = page?.total ?? 0
  const mine = user !== null && filters.created_by_id === user.id

  return (
    <div className="stack">
      <div className="row row--spread">
        <div>
          <h1>{mine ? t.list.mineTitle : t.list.title}</h1>
          {mine && <p className="muted">{t.list.mineIntro}</p>}
        </div>
        <Link to="/concepts/new" className="button">
          {t.list.newConcept}
        </Link>
      </div>

      <form className="filters" onSubmit={(event) => event.preventDefault()}>
        <label className="filters__search">
          {t.list.search}
          <input
            type="search"
            value={searchDraft}
            placeholder={t.list.searchHint}
            onChange={(event) => setSearchDraft(event.target.value)}
          />
        </label>

        <label>
          {t.list.hasLanguage}
          <LanguageSelect
            value={filters.language ?? ''}
            onChange={(code) => update({ language: code })}
            languages={workspace?.languages ?? []}
            allowEmpty
          />
        </label>

        <label title={t.list.missingLanguageHint}>
          {t.list.missingLanguage}
          <LanguageSelect
            value={filters.missing_language ?? ''}
            onChange={(code) => update({ missing_language: code })}
            languages={workspace?.languages ?? []}
            allowEmpty
          />
        </label>

        <label>
          {t.list.status}
          <select
            value={filters.status?.[0] ?? ''}
            onChange={(event) => update({ status: event.target.value || null })}
          >
            <option value="">{t.common.none}</option>
            {STATUSES.map((status) => (
              <option key={status} value={status}>
                {t.status[status]}
              </option>
            ))}
          </select>
        </label>

        <label>
          {t.list.domain}
          <select
            value={filters.domain_id?.[0] ?? ''}
            onChange={(event) => update({ domain_id: event.target.value || null })}
          >
            <option value="">{t.common.none}</option>
            {domains.map((domain) => (
              <option key={domain.id} value={domain.id}>
                {domain.name}
              </option>
            ))}
          </select>
        </label>

        <label>
          {t.list.lifecycle}
          <select
            value={filters.lifecycle ?? ''}
            onChange={(event) => update({ lifecycle: event.target.value || null })}
          >
            <option value="">{t.common.none}</option>
            <option value="active">{t.lifecycle.active}</option>
            <option value="deprecated">{t.lifecycle.deprecated}</option>
          </select>
        </label>

        <label>
          {t.list.dateField}
          <select
            value={filters.date_field ?? 'changed'}
            onChange={(event) =>
              update({ date_field: event.target.value === 'changed' ? null : event.target.value })
            }
          >
            <option value="changed">{t.list.dateChanged}</option>
            <option value="created">{t.list.dateCreated}</option>
          </select>
        </label>

        <label>
          {t.list.dateFrom}
          <input
            type="date"
            value={filters.date_from ?? ''}
            onChange={(event) => update({ date_from: event.target.value })}
          />
        </label>

        <label>
          {t.list.dateTo}
          <input
            type="date"
            value={filters.date_to ?? ''}
            onChange={(event) => update({ date_to: event.target.value })}
          />
        </label>

        {user && (
          <label className="filters__check">
            <input
              type="checkbox"
              checked={mine}
              onChange={(event) => update({ created_by_id: event.target.checked ? user.id : null })}
            />
            {t.list.mine}
          </label>
        )}

        {hasFilters && (
          <button
            type="button"
            className="button button--quiet"
            onClick={() => {
              setSearchDraft('')
              // The order is not a filter, so it stays.
              setParams([...params].filter(([key]) => (SORT_PARAMS as readonly string[]).includes(key)))
            }}
          >
            {t.list.clearFilters}
          </button>
        )}
      </form>

      <ErrorMessage error={error} />

      {loading && <Loading />}

      {!loading && page && page.items.length === 0 && (
        <p className="muted">{hasFilters ? t.list.empty : t.list.emptyUnfiltered}</p>
      )}

      {!loading && page && page.items.length > 0 && (
        <>
          <p className="muted small">
            {total} {t.list.resultCount}
            {params.get('sort') !== 'term' && ` · ${t.list.sortedByChange}`}
          </p>

          <div className="table-scroll">
            <table className="table">
              <thead>
                <tr>
                  <th>{t.list.status}</th>
                  {columns.map((code) => {
                    const direction = columnDirection(params, code)
                    return (
                      <th key={code} aria-sort={direction ?? undefined}>
                        <button
                          type="button"
                          className="sort"
                          title={t.list.sortHint}
                          onClick={() => update(nextSort(params, code))}
                        >
                          {code.toUpperCase()}
                          <span aria-hidden="true" className="sort__mark">
                            {direction === 'ascending' ? '▲' : direction === 'descending' ? '▼' : '↕'}
                          </span>
                        </button>
                      </th>
                    )
                  })}
                  <th>{t.list.domains}</th>
                </tr>
              </thead>
              <tbody>
                {page.items.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <StatusBadge status={item.status} />
                      <LifecycleBadge lifecycle={item.lifecycle} />
                    </td>

                    {columns.map((code) => {
                      const cell = item.languages[code]
                      return (
                        <td key={code}>
                          {cell ? (
                            <Link to={`/concepts/${item.id}`} className="cell">
                              <span className="cell__term">{cell.term}</span>
                              <StatusBadge status={cell.status} />
                            </Link>
                          ) : (
                            // The gap is the point of this view: an empty
                            // cell is what the "language missing" filter
                            // finds. → D12
                            <span className="cell cell--gap">{t.status.missing}</span>
                          )}
                        </td>
                      )
                    })}

                    <td className="muted small">
                      {item.domains.map((domain) => domain.name).join(', ') || t.common.none}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <Pager
            offset={offset}
            pageSize={PAGE_SIZE}
            total={total}
            onChange={(next) => update({ offset: String(next) })}
          />
        </>
      )}
    </div>
  )
}

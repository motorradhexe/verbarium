import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useLocation, useSearchParams } from 'react-router'

import { api, exportUrl, type ConceptFilters } from '../api/client'
import type { ConceptPage, Domain, TermStatus } from '../api/types'
import { useSession } from '../auth/SessionContext'
import { ErrorMessage, Loading } from '../components/Feedback'
import { LanguageSelect } from '../components/LanguageSelect'
import { LifecycleBadge, StatusBadge } from '../components/StatusBadge'
import { useI18n } from '../i18n'
import { columnCodes } from '../workspace/languages'
import { useWorkspace } from '../workspace/useWorkspace'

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
    limit: PAGE_SIZE,
    offset: Number(params.get('offset') ?? 0),
  }
}

export function TermList() {
  const { t, locale } = useI18n()
  const { user, can } = useSession()
  const location = useLocation()
  const [params, setParams] = useSearchParams()
  const [page, setPage] = useState<ConceptPage | null>(null)
  const [domains, setDomains] = useState<Domain[]>([])
  const [error, setError] = useState<unknown>(null)
  const [loading, setLoading] = useState(true)

  const filters = useMemo(() => filtersFromParams(params), [params])
  const workspace = useWorkspace()
  const offset = filters.offset ?? 0

  // Typing updates the URL only once the user pauses; without this every
  // keystroke would be a request.
  const query = filters.query ?? ''
  const [searchDraft, setSearchDraft] = useState(query)
  // The other direction: the address can change without the field, through
  // the browser's back button or a link in the header.
  const [shownQuery, setShownQuery] = useState(query)
  if (query !== shownQuery) {
    setShownQuery(query)
    setSearchDraft(query)
  }
  useEffect(() => {
    if (query === searchDraft) return
    const timer = setTimeout(() => update({ query: searchDraft }, { replace: true }), 300)
    return () => clearTimeout(timer)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchDraft, params])

  const [filtersOpen, setFiltersOpen] = useState(false)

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

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setPage(await api.listConcepts(filters))
    } catch (failure) {
      setError(failure)
    } finally {
      setLoading(false)
    }
  }, [filters])

  useEffect(() => {
    void load()
  }, [load])

  function update(
    changes: Record<string, string | string[] | null>,
    options?: { replace: boolean },
  ) {
    const next = new URLSearchParams(params)
    // Whatever is typed but not yet applied goes along, or choosing a filter
    // right after typing would drop it.
    for (const [key, value] of Object.entries({ query: searchDraft, ...changes })) {
      next.delete(key)
      if (value === null || value === '') continue
      for (const item of Array.isArray(value) ? value : [value]) next.append(key, item)
    }
    // A filter change invalidates the page you were on — but paging itself
    // must keep the offset it just set.
    if (!('offset' in changes)) next.delete('offset')
    setParams(next, options)
  }

  const hasFilters = [...params.keys()].some((key) => key !== 'offset')
  const activeFilters = new Set(
    [...params.keys()].filter((key) => key !== 'offset' && key !== 'query'),
  ).size
  const total = page?.total ?? 0
  // A German Excel only splits a CSV file into columns at semicolons.
  const delimiter = locale === 'de' ? 'semicolon' : 'comma'
  const mine = user !== null && filters.created_by_id === user.id

  return (
    <div className="stack">
      <div className="row row--spread">
        <div>
          <h1>{mine ? t.list.mineTitle : t.list.title}</h1>
          {mine && <p className="muted">{t.list.mineIntro}</p>}
        </div>
        <div className="row">
          {can('editor') && (
            <Link to="/import" className="button button--quiet">
              {t.importCsv.link}
            </Link>
          )}
          {can('contributor') && (
            <Link to="/concepts/new" className="button">
              {t.list.newConcept}
            </Link>
          )}
        </div>
      </div>

      <form
        className={`filters ${filtersOpen ? 'filters--open' : ''}`}
        onSubmit={(event) => event.preventDefault()}
      >
        <label className="filters__search">
          {t.list.search}
          <input
            type="search"
            value={searchDraft}
            placeholder={t.list.searchHint}
            onChange={(event) => setSearchDraft(event.target.value)}
          />
        </label>

        {/* Only on narrow screens, where the filters would push the list off
            the page. */}
        <button
          type="button"
          className="button button--quiet filters__toggle"
          aria-expanded={filtersOpen}
          onClick={() => setFiltersOpen((open) => !open)}
        >
          {t.list.filters}
          {activeFilters > 0 && ` (${activeFilters})`}
        </button>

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
              setParams({})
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
          </p>

          <div className="table-scroll">
            <table className="table">
              <thead>
                <tr>
                  <th>{t.list.status}</th>
                  {columns.map((code) => (
                    <th key={code}>{code.toUpperCase()}</th>
                  ))}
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
                            <Link
                              to={`/concepts/${item.id}`}
                              state={{ listSearch: location.search }}
                              className="cell"
                            >
                              <span className="cell__term">{cell.term}</span>
                              <StatusBadge status={cell.status} />
                            </Link>
                          ) : (
                            // The gap is the point of this view: an empty
                            // cell is what the "language missing" filter
                            // finds. A link too: it leads to where it can be
                            // filled, and a concept without any entry has no
                            // other way in. → D12
                            <Link
                              to={`/concepts/${item.id}`}
                              state={{ listSearch: location.search }}
                              className="cell cell--gap"
                            >
                              {t.status.missing}
                            </Link>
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

          <div className="row row--spread">
            <button
              type="button"
              className="button button--quiet"
              disabled={offset === 0}
              onClick={() => update({ offset: String(Math.max(0, offset - PAGE_SIZE)) })}
            >
              {t.list.previous}
            </button>
            <span className="muted small">
              {offset + 1}–{Math.min(offset + PAGE_SIZE, total)} {t.common.of} {total}
            </span>
            <button
              type="button"
              className="button button--quiet"
              disabled={offset + PAGE_SIZE >= total}
              onClick={() => update({ offset: String(offset + PAGE_SIZE) })}
            >
              {t.list.next}
            </button>
          </div>

          <p className="muted small">
            {t.list.export}{' '}
            <a href={exportUrl(filters, 'concepts', delimiter)} download>
              {t.list.exportConcepts}
            </a>{' '}
            ·{' '}
            <a href={exportUrl(filters, 'designations', delimiter)} download>
              {t.list.exportDesignations}
            </a>
          </p>
        </>
      )}
    </div>
  )
}

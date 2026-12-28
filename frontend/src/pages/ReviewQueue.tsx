import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'

import { api } from '../api/client'
import type { QueueScope, ReviewQueuePage } from '../api/types'
import { Assignment } from '../components/Assignment'
import { ErrorMessage, Loading } from '../components/Feedback'
import { Pager } from '../components/Pager'
import { StatusBadge } from '../components/StatusBadge'
import { useI18n } from '../i18n'

const PAGE_SIZE = 25
const SCOPES: QueueScope[] = ['open', 'mine', 'all']

/** What the signed-in role can review now. Scoped by role on the server,
 *  so there is no role filter to set first. → D12 */
export function ReviewQueue() {
  const { t } = useI18n()
  const [scope, setScope] = useState<QueueScope>('open')
  // The rows remember which scope they were loaded for: after a switch, the
  // old rows are not shown while the new ones load.
  const [loaded, setLoaded] = useState<{ scope: QueueScope; page: ReviewQueuePage } | null>(null)
  const [offset, setOffset] = useState(0)
  const [error, setError] = useState<unknown>(null)
  // Only the latest request may fill the table; an earlier, slower one —
  // another scope, or a reload after claiming — is dropped.
  const latest = useRef(0)

  const load = useCallback(async () => {
    const request = ++latest.current
    setError(null)
    try {
      const result = await api.reviewQueue(scope, PAGE_SIZE, offset)
      if (request !== latest.current) return
      if (result.items.length === 0 && result.total > 0) {
        // The last entry of the last page is done: go to what is the last
        // page now, rather than claiming there is nothing left.
        setOffset(Math.floor((result.total - 1) / PAGE_SIZE) * PAGE_SIZE)
        return
      }
      setLoaded({ scope, page: result })
    } catch (failure) {
      if (request === latest.current) setError(failure)
    }
  }, [scope, offset])

  const page = loaded?.scope === scope ? loaded.page : null
  const entries = page?.items ?? null

  useEffect(() => {
    void load()
  }, [load])

  return (
    <div className="stack">
      <div>
        <h1>{t.queue.title}</h1>
        <p className="muted">{t.queue.intro}</p>
      </div>

      <label className="inline-field">
        {t.queue.scope}
        <select value={scope} onChange={(event) => {
            setScope(event.target.value as QueueScope)
            setOffset(0)
          }}
        >
          {SCOPES.map((option) => (
            <option key={option} value={option}>
              {t.queue[option]}
            </option>
          ))}
        </select>
      </label>

      <ErrorMessage error={error} />
      {entries === null && !error && <Loading />}
      {entries?.length === 0 && <p className="muted">{t.queue.empty}</p>}

      {page && entries && entries.length > 0 && (
        <>
          <p className="muted small">
            {page.total} {t.queue.waiting}
          </p>
          <div className="table-scroll">
            <table className="table">
              <thead>
                <tr>
                  <th>{t.queue.language}</th>
                  <th>{t.queue.term}</th>
                  <th>{t.queue.status}</th>
                  <th>{t.queue.assignment}</th>
                </tr>
              </thead>
              <tbody>
                {entries.map((entry) => (
                  <tr key={entry.id}>
                    <td>{entry.language_code.toUpperCase()}</td>
                    <td>
                      <Link to={`/concepts/${entry.concept_id}`}>{entry.term}</Link>
                    </td>
                    <td>
                      <StatusBadge status={entry.status} />
                    </td>
                    <td>
                      <Assignment entry={entry} onChanged={() => void load()} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pager offset={page.offset} pageSize={PAGE_SIZE} total={page.total} onChange={setOffset} />
        </>
      )}
    </div>
  )
}

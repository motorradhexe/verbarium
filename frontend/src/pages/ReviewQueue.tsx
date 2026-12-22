import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'

import { api } from '../api/client'
import type { QueueScope, TermEntry } from '../api/types'
import { Assignment } from '../components/Assignment'
import { ErrorMessage, Loading } from '../components/Feedback'
import { StatusBadge } from '../components/StatusBadge'
import { useI18n } from '../i18n'

const SCOPES: QueueScope[] = ['open', 'mine', 'all']

/** What the signed-in role can review now. Scoped by role on the server,
 *  so there is no role filter to set first. → D12 */
export function ReviewQueue() {
  const { t } = useI18n()
  const [scope, setScope] = useState<QueueScope>('open')
  // The rows remember which scope they were loaded for: after a switch, the
  // old rows are not shown while the new ones load.
  const [loaded, setLoaded] = useState<{ scope: QueueScope; entries: TermEntry[] } | null>(null)
  const [error, setError] = useState<unknown>(null)
  // Only the latest request may fill the table; an earlier, slower one —
  // another scope, or a reload after claiming — is dropped.
  const latest = useRef(0)

  const load = useCallback(async () => {
    const request = ++latest.current
    setError(null)
    try {
      const result = await api.reviewQueue(scope)
      if (request === latest.current) setLoaded({ scope, entries: result })
    } catch (failure) {
      if (request === latest.current) setError(failure)
    }
  }, [scope])

  const entries = loaded?.scope === scope ? loaded.entries : null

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
        <select value={scope} onChange={(event) => setScope(event.target.value as QueueScope)}>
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

      {entries && entries.length > 0 && (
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
      )}
    </div>
  )
}

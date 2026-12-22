import { useState } from 'react'

import { api } from '../api/client'
import type { TermEntry } from '../api/types'
import { useSession } from '../auth/SessionContext'
import { useI18n } from '../i18n'
import { ErrorMessage } from './Feedback'

/** Who handles an entry, and claiming or releasing it. → D2
 *
 *  Names other than one's own are not shown: the account list is for
 *  Admins. "Someone else" is what a reviewer needs to know to leave it be.
 */
export function Assignment({ entry, onChanged }: { entry: TermEntry; onChanged: () => void }) {
  const { t } = useI18n()
  const { user, can } = useSession()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<unknown>(null)

  const mine = user !== null && entry.assignee_id === user.id
  const label = mine
    ? t.entry.assignedToYou
    : entry.assignee_id
      ? t.entry.assignedToSomeone
      : t.entry.unassigned

  async function assign(assigneeId: string | null) {
    setBusy(true)
    setError(null)
    try {
      await api.assignTerm(entry.id, assigneeId)
      onChanged()
    } catch (failure) {
      setError(failure)
    } finally {
      setBusy(false)
    }
  }

  return (
    <span className="row assignment">
      <span className={mine ? 'assignment__mine' : 'muted'}>{label}</span>
      {user && can('reviewer') && (
        <button
          type="button"
          className="button button--quiet"
          disabled={busy}
          onClick={() => void assign(mine ? null : user.id)}
        >
          {mine ? t.entry.release : entry.assignee_id ? t.entry.takeOver : t.entry.claim}
        </button>
      )}
      <ErrorMessage error={error} />
    </span>
  )
}

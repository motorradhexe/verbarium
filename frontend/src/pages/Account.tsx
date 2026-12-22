import { useState, type FormEvent } from 'react'

import { ApiError, api } from '../api/client'
import { useSession } from '../auth/SessionContext'
import { ErrorMessage } from '../components/Feedback'
import { useI18n } from '../i18n'

/** Your own account: who you are, and changing your password. */
export function Account() {
  const { t } = useI18n()
  const { user, refresh } = useSession()
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [error, setError] = useState<unknown>(null)
  const [busy, setBusy] = useState(false)

  if (!user) return null

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setBusy(true)
    try {
      await api.changePassword(current, next)
      // The backend ended every session, this one included: back to sign-in.
      await refresh()
    } catch (failure) {
      setError(failure)
    } finally {
      setBusy(false)
    }
  }

  const wrongPassword = error instanceof ApiError && error.isForbidden

  return (
    <div className="narrow stack">
      <h1>{t.account.title}</h1>
      <p>
        {user.display_name} · {user.email} · {t.role[user.role]}
      </p>

      <form className="panel stack" onSubmit={submit}>
        <h2>{t.account.changePassword}</h2>
        <label>
          {t.account.currentPassword}
          <input
            type="password"
            autoComplete="current-password"
            required
            value={current}
            onChange={(event) => setCurrent(event.target.value)}
          />
        </label>
        <label>
          {t.account.newPassword}
          <input
            type="password"
            autoComplete="new-password"
            minLength={12}
            required
            value={next}
            onChange={(event) => setNext(event.target.value)}
          />
        </label>
        <p className="muted small">{t.account.passwordHint}</p>
        {wrongPassword ? (
          <p className="error" role="alert">
            {t.account.wrongPassword}
          </p>
        ) : (
          <ErrorMessage error={error} />
        )}
        <div className="row">
          <button type="submit" className="button" disabled={busy}>
            {t.account.changePassword}
          </button>
        </div>
      </form>
    </div>
  )
}

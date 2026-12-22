import { useState, type FormEvent } from 'react'

import { ApiError } from '../api/client'
import { ErrorMessage } from '../components/Feedback'
import { useSession } from '../auth/SessionContext'
import { useI18n } from '../i18n'

/** `intro` says why someone who was signed in has to do it again. */
export function Login({ intro }: { intro?: string }) {
  const { t } = useI18n()
  const { signIn } = useSession()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<unknown>(null)
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setBusy(true)
    try {
      await signIn(email, password)
    } catch (failure) {
      setError(failure)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="narrow">
      <h1>{t.login.title}</h1>
      {intro && <p>{intro}</p>}

      <form onSubmit={submit} className="stack">
        <label>
          {t.login.email}
          <input
            type="email"
            value={email}
            autoComplete="username"
            required
            onChange={(event) => setEmail(event.target.value)}
          />
        </label>

        <label>
          {t.login.password}
          <input
            type="password"
            value={password}
            autoComplete="current-password"
            required
            onChange={(event) => setPassword(event.target.value)}
          />
        </label>

        {/* The two answers a sign-in expects get the user's language; anything
            else (server down, validation) goes through the generic path. */}
        {error instanceof ApiError && error.isUnauthenticated ? (
          <p className="error" role="alert">
            {t.login.failed}
          </p>
        ) : error instanceof ApiError && error.status === 429 ? (
          <p className="error" role="alert">
            {t.login.throttled}
          </p>
        ) : (
          <ErrorMessage error={error} />
        )}

        <button type="submit" className="button" disabled={busy}>
          {t.login.submit}
        </button>
      </form>
    </div>
  )
}

import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Navigate } from 'react-router'

import { api } from '../api/client'
import type { Domain, Role, UserProfile, WorkspaceLanguage } from '../api/types'
import { ROLE_ORDER } from '../api/types'
import { useSession } from '../auth/SessionContext'
import { ErrorMessage, Loading } from '../components/Feedback'
import { useI18n } from '../i18n'
import { localiseConflict } from '../workspace/conflicts'
import { languageLabel, moveUp, normaliseCode } from '../workspace/languages'
import { reloadWorkspace, useWorkspace } from '../workspace/useWorkspace'

/** Accounts and workspace for admins; domains for editors and above. */
export function Admin() {
  const { t } = useI18n()
  const { can } = useSession()

  if (!can('editor')) return <Navigate to="/" replace />

  return (
    <div className="stack">
      <h1>{t.admin.title}</h1>
      {can('admin') && <Accounts />}
      {can('admin') && <WorkspaceSettings />}
      <Domains />
    </div>
  )
}

// --- Accounts ---------------------------------------------------------------

function Accounts() {
  const { t } = useI18n()
  const { user: me, refresh } = useSession()
  const [users, setUsers] = useState<UserProfile[] | null>(null)
  const [error, setError] = useState<unknown>(null)
  const [resetting, setResetting] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      setUsers(await api.listUsers())
    } catch (failure) {
      setError(failure)
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  async function change(id: string, fields: { role?: Role; is_active?: boolean }) {
    setError(null)
    setNotice(null)
    try {
      await api.updateUser(id, fields)
      if (id === me?.id) {
        // Your own role or access changed: the session decides what you may
        // see now, and the account list may no longer be yours to load.
        await refresh()
        return
      }
      await load()
    } catch (failure) {
      setError(failure)
    }
  }

  return (
    <section className="panel stack">
      <h2>{t.admin.accounts}</h2>
      <p className="muted">{t.admin.accountsIntro}</p>
      <ErrorMessage error={error} />
      {notice && (
        <p className="notice" role="status">
          {notice}
        </p>
      )}

      {users === null ? (
        <Loading />
      ) : (
        <div className="table-scroll">
          <table className="table">
            <thead>
              <tr>
                <th>{t.admin.name}</th>
                <th>{t.admin.email}</th>
                <th>{t.admin.role}</th>
                <th>{t.admin.active}</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {users.map((account) => (
                <tr key={account.id} className={account.is_active ? undefined : 'muted'}>
                  <td>
                    {account.display_name}
                    {account.id === me?.id && <span className="muted"> ({t.admin.you})</span>}
                  </td>
                  <td>{account.email}</td>
                  <td>
                    <select
                      aria-label={`${t.admin.role}: ${account.display_name}`}
                      value={account.role}
                      onChange={(event) => change(account.id, { role: event.target.value as Role })}
                    >
                      {ROLE_ORDER.map((role) => (
                        <option key={role} value={role}>
                          {t.role[role]}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td>
                    <button
                      type="button"
                      className="button button--quiet"
                      onClick={() => change(account.id, { is_active: !account.is_active })}
                    >
                      {account.is_active ? t.admin.deactivate : t.admin.reactivate}
                    </button>
                    {!account.is_active && <span className="muted small"> {t.admin.inactive}</span>}
                  </td>
                  <td>
                    {resetting === account.id ? (
                      <PasswordReset
                        account={account}
                        onDone={(message) => {
                          setResetting(null)
                          setNotice(message)
                          // A reset ends all of the person's sessions —
                          // yours too, if it was your own account.
                          if (account.id === me?.id) void refresh()
                        }}
                        onCancel={() => setResetting(null)}
                      />
                    ) : (
                      <button
                        type="button"
                        className="button button--quiet"
                        onClick={() => {
                          setNotice(null)
                          setResetting(account.id)
                        }}
                      >
                        {t.admin.setPassword}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <NewAccount onCreated={load} />
    </section>
  )
}

function PasswordReset({
  account,
  onDone,
  onCancel,
}: {
  account: UserProfile
  onDone: (message: string) => void
  onCancel: () => void
}) {
  const { t } = useI18n()
  const [password, setPassword] = useState('')
  const [error, setError] = useState<unknown>(null)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    try {
      await api.resetPassword(account.id, password)
      onDone(t.admin.passwordSet)
    } catch (failure) {
      setError(failure)
    }
  }

  return (
    <form className="stack" onSubmit={submit}>
      <label>
        {t.admin.newPassword}
        <input
          type="text"
          autoComplete="off"
          minLength={12}
          required
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
      </label>
      <p className="muted small">{t.admin.passwordHint}</p>
      <ErrorMessage error={error} />
      <div className="row">
        <button type="submit" className="button">
          {t.common.save}
        </button>
        <button type="button" className="button button--quiet" onClick={onCancel}>
          {t.common.cancel}
        </button>
      </div>
    </form>
  )
}

function NewAccount({ onCreated }: { onCreated: () => Promise<void> }) {
  const { t } = useI18n()
  const [email, setEmail] = useState('')
  const [name, setName] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<Role>('viewer')
  const [error, setError] = useState<unknown>(null)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    try {
      await api.createUser({ email, display_name: name, password, role })
      setEmail('')
      setName('')
      setPassword('')
      setRole('viewer')
      await onCreated()
    } catch (failure) {
      setError(failure)
    }
  }

  return (
    <form className="stack" onSubmit={submit}>
      <h3>{t.admin.newAccount}</h3>
      <div className="filters">
        <label>
          {t.admin.name}
          <input required value={name} onChange={(event) => setName(event.target.value)} />
        </label>
        <label>
          {t.admin.email}
          <input
            type="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </label>
        <label>
          {t.admin.password}
          <input
            type="text"
            autoComplete="off"
            minLength={12}
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
        </label>
        <label>
          {t.admin.role}
          <select value={role} onChange={(event) => setRole(event.target.value as Role)}>
            {ROLE_ORDER.map((option) => (
              <option key={option} value={option}>
                {t.role[option]}
              </option>
            ))}
          </select>
        </label>
      </div>
      <p className="muted small">{t.admin.passwordHint}</p>
      <ErrorMessage error={error} />
      <div className="row">
        <button type="submit" className="button">
          {t.admin.create}
        </button>
      </div>
    </form>
  )
}

// --- Workspace ----------------------------------------------------------------

function WorkspaceSettings() {
  const { t, locale } = useI18n()
  const workspace = useWorkspace()
  const [name, setName] = useState<string | null>(null)
  const [languages, setLanguages] = useState<WorkspaceLanguage[] | null>(null)
  const [newCode, setNewCode] = useState('')
  const [error, setError] = useState<unknown>(null)
  const [saved, setSaved] = useState(false)

  // The form starts from the loaded workspace and keeps its own edits.
  const currentName = name ?? workspace?.name ?? ''
  const currentLanguages = languages ?? workspace?.languages ?? []

  if (!workspace) return <Loading />

  async function saveName(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setSaved(false)
    try {
      await api.renameWorkspace(currentName)
      await reloadWorkspace()
      setName(null)
      setSaved(true)
    } catch (failure) {
      setError(failure)
    }
  }

  async function saveLanguages() {
    setError(null)
    setSaved(false)
    try {
      await api.setLanguages(
        currentLanguages.map((language) => ({ code: language.code, name: language.name || undefined })),
      )
      await reloadWorkspace()
      setLanguages(null)
      setSaved(true)
    } catch (failure) {
      setError(localiseConflict(failure, t.admin))
    }
  }

  function add(event: FormEvent) {
    event.preventDefault()
    const code = normaliseCode(newCode)
    if (!code || currentLanguages.some((language) => language.code === code)) return
    // The server fills in the ISO name for a language sent without one.
    setLanguages([...currentLanguages, { code, name: '', position: currentLanguages.length }])
    setNewCode('')
  }

  return (
    <section className="panel stack">
      <h2>{t.admin.workspace}</h2>

      <form className="row" onSubmit={saveName}>
        <label>
          {t.admin.workspaceName}
          <input required value={currentName} onChange={(event) => setName(event.target.value)} />
        </label>
        <button type="submit" className="button button--quiet">
          {t.common.save}
        </button>
      </form>

      <h3>{t.admin.languages}</h3>
      <p className="muted small">{t.admin.languagesIntro}</p>
      <ul className="language-list">
        {currentLanguages.map((language, index) => (
          <li key={language.code} className="row">
            <span className="panel__lang">{language.code.toUpperCase()}</span>
            <span>{languageLabel(language, locale)}</span>
            <button
              type="button"
              className="button button--quiet"
              aria-label={`${t.designation.moveUp}: ${language.code}`}
              disabled={index === 0}
              onClick={() => setLanguages(moveUp(currentLanguages, index))}
            >
              ↑
            </button>
            <button
              type="button"
              className="button button--quiet"
              aria-label={`${t.designation.remove}: ${language.code}`}
              disabled={currentLanguages.length === 1}
              onClick={() =>
                setLanguages(currentLanguages.filter((item) => item.code !== language.code))
              }
            >
              {t.designation.remove}
            </button>
          </li>
        ))}
      </ul>

      <form className="row" onSubmit={add}>
        <label>
          {t.admin.languageCode}
          <input
            value={newCode}
            maxLength={2}
            placeholder="fr"
            className="input--code"
            onChange={(event) => setNewCode(event.target.value)}
          />
        </label>
        <button type="submit" className="button button--quiet">
          + {t.admin.addLanguage}
        </button>
      </form>

      <ErrorMessage error={error} />
      {saved && (
        <p className="notice" role="status">
          {t.admin.saved}
        </p>
      )}
      <div className="row">
        <button
          type="button"
          className="button"
          disabled={languages === null}
          onClick={() => void saveLanguages()}
        >
          {t.admin.saveLanguages}
        </button>
        {languages !== null && (
          <button type="button" className="button button--quiet" onClick={() => setLanguages(null)}>
            {t.common.cancel}
          </button>
        )}
      </div>
    </section>
  )
}

// --- Domains ----------------------------------------------------------------

function Domains() {
  const { t } = useI18n()
  const [domains, setDomains] = useState<Domain[] | null>(null)
  const [editing, setEditing] = useState<{ id: string; name: string } | null>(null)
  const [newName, setNewName] = useState('')
  const [error, setError] = useState<unknown>(null)

  const load = useCallback(async () => {
    try {
      setDomains(await api.listDomains())
    } catch (failure) {
      setError(failure)
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  async function attempt(action: () => Promise<unknown>) {
    setError(null)
    try {
      await action()
      await load()
      return true
    } catch (failure) {
      setError(localiseConflict(failure, t.admin))
      return false
    }
  }

  return (
    <section className="panel stack">
      <h2>{t.admin.domains}</h2>
      <p className="muted small">{t.admin.domainsIntro}</p>
      <ErrorMessage error={error} />

      {domains === null ? (
        <Loading />
      ) : (
        <ul className="language-list">
          {domains.map((domain) =>
            editing?.id === domain.id ? (
              <li key={domain.id}>
                <form
                  className="row"
                  onSubmit={async (event) => {
                    event.preventDefault()
                    if (await attempt(() => api.renameDomain(domain.id, editing.name))) {
                      setEditing(null)
                    }
                  }}
                >
                  <input
                    aria-label={t.admin.rename}
                    required
                    value={editing.name}
                    onChange={(event) => setEditing({ id: domain.id, name: event.target.value })}
                  />
                  <button type="submit" className="button">
                    {t.common.save}
                  </button>
                  <button
                    type="button"
                    className="button button--quiet"
                    onClick={() => setEditing(null)}
                  >
                    {t.common.cancel}
                  </button>
                </form>
              </li>
            ) : (
              <li key={domain.id} className="row">
                <span>{domain.name}</span>
                <button
                  type="button"
                  className="button button--quiet"
                  aria-label={`${t.admin.rename}: ${domain.name}`}
                  onClick={() => setEditing({ id: domain.id, name: domain.name })}
                >
                  {t.admin.rename}
                </button>
                <button
                  type="button"
                  className="button button--quiet"
                  aria-label={`${t.admin.delete}: ${domain.name}`}
                  onClick={() => void attempt(() => api.deleteDomain(domain.id))}
                >
                  {t.admin.delete}
                </button>
              </li>
            ),
          )}
        </ul>
      )}

      <form
        className="row"
        onSubmit={async (event) => {
          event.preventDefault()
          if (await attempt(() => api.createDomain(newName))) setNewName('')
        }}
      >
        <label>
          {t.admin.newDomain}
          <input required value={newName} onChange={(event) => setNewName(event.target.value)} />
        </label>
        <button type="submit" className="button button--quiet">
          {t.admin.create}
        </button>
      </form>
    </section>
  )
}

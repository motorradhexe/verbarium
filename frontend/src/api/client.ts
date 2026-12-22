/** Thin fetch wrapper around the backend.
 *
 *  Relative URLs throughout: the dev server proxies `/api` to the backend, and
 *  in production both are served from the same origin. The session cookie is
 *  HTTP-only, so there is no token to attach — `credentials: same-origin` is
 *  all that is needed.
 */

import type {
  ChangeHistoryEntry,
  Concept,
  ConceptPage,
  Domain,
  Finding,
  ImportOptions,
  ImportResult,
  QueueScope,
  Role,
  ReviewComment,
  SimilarDesignation,
  TermEntry,
  TransitionAction,
  UserProfile,
  Workspace,
} from './types'

export class ApiError extends Error {
  constructor(
    readonly status: number,
    /** The backend's `detail`, or a fallback. Safe to show to a user. */
    readonly detail: string,
  ) {
    super(`${status}: ${detail}`)
    this.name = 'ApiError'
  }

  /** Not signed in, or the session expired. */
  get isUnauthenticated(): boolean {
    return this.status === 401
  }

  /** Signed in, but the role is not enough. */
  get isForbidden(): boolean {
    return this.status === 403
  }

  /** Someone else changed the entity first, or the workflow refused the move. */
  get isConflict(): boolean {
    return this.status === 409
  }
}

/** Pull a readable message out of whatever the backend returned.
 *
 *  FastAPI answers validation errors with a list of objects rather than a
 *  string, so a naive `detail` would render as "[object Object]".
 */
export function extractDetail(payload: unknown, fallback: string): string {
  if (typeof payload !== 'object' || payload === null) return fallback

  const detail = (payload as { detail?: unknown }).detail
  if (typeof detail === 'string') return detail

  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        if (typeof item !== 'object' || item === null) return null
        const { loc, msg } = item as { loc?: unknown[]; msg?: string }
        if (!msg) return null
        const field = Array.isArray(loc) ? loc.filter((part) => part !== 'body').join('.') : ''
        return field ? `${field}: ${msg}` : msg
      })
      .filter((message): message is string => Boolean(message))

    if (messages.length > 0) return messages.join('; ')
  }

  return fallback
}

const expiryListeners = new Set<() => void>()

/** Calls back when a request is refused because the session has ended.
 *  Returns the function to unsubscribe. */
export function onSessionExpired(listener: () => void): () => void {
  expiryListeners.add(listener)
  return () => expiryListeners.delete(listener)
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`/api${path}`, {
    ...init,
    credentials: 'same-origin',
    headers: {
      ...(init.body ? { 'Content-Type': 'application/json' } : {}),
      ...init.headers,
    },
  })

  if (!response.ok) {
    let payload: unknown = null
    try {
      payload = await response.json()
    } catch {
      // A response without a JSON body — the status still tells us enough.
    }
    // Under /auth a 401 is an answer, not a surprise: nobody signed in yet,
    // or a wrong password.
    if (response.status === 401 && !path.startsWith('/auth/')) {
      for (const listener of expiryListeners) listener()
    }
    throw new ApiError(response.status, extractDetail(payload, response.statusText))
  }

  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

function query(params: Record<string, string | string[] | number | undefined>): string {
  const search = new URLSearchParams()

  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === '') continue
    if (Array.isArray(value)) {
      for (const item of value) search.append(key, item)
    } else {
      search.append(key, String(value))
    }
  }

  const rendered = search.toString()
  return rendered ? `?${rendered}` : ''
}

export interface ConceptFilters {
  /** Index signature so the filters can be handed straight to `query`. */
  [key: string]: string | string[] | number | undefined
  query?: string
  language?: string
  missing_language?: string
  status?: string[]
  domain_id?: string[]
  lifecycle?: string
  assignee_id?: string
  /** Entries this user created — "my proposals". → D12 */
  created_by_id?: string
  /** → D13 */
  date_field?: string
  date_from?: string
  date_to?: string
  limit?: number
  offset?: number
}

/** Where to download the approved entries of what the list shows. A plain
 *  link, so the browser handles the file; the session cookie goes along. */
export function exportUrl(
  filters: ConceptFilters,
  layout: 'concepts' | 'designations',
  delimiter: 'comma' | 'semicolon',
): string {
  return `/api/export/csv${query({ ...filters, limit: undefined, offset: undefined, layout, delimiter })}`
}

export const api = {
  setupStatus: () => request<{ completed: boolean }>('/setup'),
  runSetup: (body: unknown) =>
    request<UserProfile>('/setup', { method: 'POST', body: JSON.stringify(body) }),

  login: (email: string, password: string) =>
    request<UserProfile>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),
  logout: () => request<void>('/auth/logout', { method: 'POST' }),
  me: () => request<UserProfile>('/auth/me'),

  changePassword: (currentPassword: string, newPassword: string) =>
    request<void>('/auth/password', {
      method: 'POST',
      body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
    }),

  workspace: () => request<Workspace>('/workspace'),
  renameWorkspace: (name: string) =>
    request<Workspace>('/workspace', { method: 'PATCH', body: JSON.stringify({ name }) }),
  /** The complete, ordered list; languages left out are removed. */
  setLanguages: (languages: { code: string; name?: string }[]) =>
    request<Workspace>('/workspace/languages', {
      method: 'PUT',
      body: JSON.stringify({ languages }),
    }),

  listDomains: () => request<Domain[]>('/domains'),
  createDomain: (name: string) =>
    request<Domain>('/domains', { method: 'POST', body: JSON.stringify({ name }) }),
  renameDomain: (id: string, name: string) =>
    request<Domain>(`/domains/${id}`, { method: 'PATCH', body: JSON.stringify({ name }) }),
  deleteDomain: (id: string) => request<void>(`/domains/${id}`, { method: 'DELETE' }),

  listConcepts: (filters: ConceptFilters) => request<ConceptPage>(`/concepts${query(filters)}`),
  getConcept: (id: string) => request<Concept>(`/concepts/${id}`),
  createConcept: (body: unknown) =>
    request<Concept>('/concepts', { method: 'POST', body: JSON.stringify(body) }),
  updateConcept: (id: string, version: number, domainIds: string[]) =>
    request<Concept>(`/concepts/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ version, domain_ids: domainIds }),
    }),
  deprecateConcept: (id: string, supersededBy: string | null) =>
    request<Concept>(`/concepts/${id}/deprecate`, {
      method: 'POST',
      body: JSON.stringify({ superseded_by_id: supersededBy }),
    }),
  reactivateConcept: (id: string) =>
    request<Concept>(`/concepts/${id}/reactivate`, { method: 'POST' }),
  addTerm: (conceptId: string, body: unknown) =>
    request<TermEntry>(`/concepts/${conceptId}/terms`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  updateTerm: (id: string, version: number, fields: Record<string, unknown>) =>
    request<TermEntry>(`/terms/${id}`, {
      method: 'PATCH',
      // The version travels with every write so a stale edit is refused
      // rather than silently overwriting someone else's. → D4
      body: JSON.stringify({ version, ...fields }),
    }),
  /** Carries the version the user was looking at, so nobody approves a text
   *  that changed in the meantime. → D4 */
  transitionTerm: (id: string, version: number, action: TransitionAction, comment?: string) =>
    request<TermEntry>(`/terms/${id}/transition`, {
      method: 'POST',
      body: JSON.stringify({ version, action, comment: comment ?? null }),
    }),
  assignTerm: (id: string, assigneeId: string | null) =>
    request<TermEntry>(`/terms/${id}/assignee`, {
      method: 'POST',
      body: JSON.stringify({ assignee_id: assigneeId }),
    }),
  /** What the signed-in role can review now. → D12 */
  reviewQueue: (scope: QueueScope) =>
    request<TermEntry[]>(`/terms/review-queue${query({ scope })}`),
  /** The duplicate hint. → D12 */
  similarTerms: (text: string, language?: string, excludeTermId?: string) =>
    request<SimilarDesignation[]>(
      `/terms/similar${query({ text, language, exclude_term_id: excludeTermId })}`,
    ),
  termComments: (id: string) => request<ReviewComment[]>(`/terms/${id}/comments`),
  termHistory: (id: string) => request<ChangeHistoryEntry[]>(`/terms/${id}/history`),

  /** Forbidden, deprecated, and retired wording in a text. → D21 */
  checkText: (text: string, language: string) =>
    request<{ findings: Finding[] }>('/check', {
      method: 'POST',
      body: JSON.stringify({ text, language }),
    }),
  importCsv: (body: ImportOptions & { dry_run: boolean }) =>
    request<ImportResult>('/import/csv', { method: 'POST', body: JSON.stringify(body) }),

  listUsers: () => request<UserProfile[]>('/users'),
  createUser: (body: { email: string; display_name: string; password: string; role: Role }) =>
    request<UserProfile>('/users', { method: 'POST', body: JSON.stringify(body) }),
  updateUser: (id: string, fields: { role?: Role; is_active?: boolean; display_name?: string }) =>
    request<UserProfile>(`/users/${id}`, { method: 'PATCH', body: JSON.stringify(fields) }),
  resetPassword: (id: string, newPassword: string) =>
    request<void>(`/users/${id}/password`, {
      method: 'POST',
      body: JSON.stringify({ new_password: newPassword }),
    }),
}

import { Fragment, useCallback, useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router'

import { ApiError, api } from '../api/client'
import type { Concept, Designation, TermEntry, TransitionAction } from '../api/types'
import { useSession } from '../auth/SessionContext'
import { Assignment } from '../components/Assignment'
import { DomainEditor, RetireDialog } from '../components/ConceptControls'
import { ErrorMessage, Loading } from '../components/Feedback'
import { LifecycleBadge, StatusBadge } from '../components/StatusBadge'
import { useI18n } from '../i18n'
import { byUsage } from './designations'
import { EntryEditor } from './EntryEditor'

/** What to call a concept, which has no name of its own.
 *
 *  The entry in the interface language if there is one, otherwise the first
 *  entry — a detail page whose heading is only a status badge leaves the
 *  reader guessing what they are looking at.
 */
export function conceptTitle(entries: TermEntry[], locale: string): string | null {
  if (entries.length === 0) return null
  const preferred = entries.find((entry) => entry.language_code === locale)
  return (preferred ?? entries[0]).term
}

/** Which transitions to offer, given the entry's status and the role held.
 *
 *  The backend is the authority — it refuses anything else — but offering a
 *  button that always fails is its own kind of broken.
 */
export function availableActions(
  status: TermEntry['status'],
  can: (role: 'contributor' | 'reviewer' | 'approver') => boolean,
): TransitionAction[] {
  const actions: TransitionAction[] = []

  if (status === 'draft' && can('contributor')) actions.push('submit')
  if (status === 'proposed' && can('reviewer')) actions.push('start_review')
  if ((status === 'proposed' || status === 'in_review') && can('reviewer')) {
    actions.push('request_changes')
  }
  if (status === 'in_review' && can('approver')) actions.push('approve')
  if ((status === 'proposed' || status === 'in_review') && can('approver')) actions.push('reject')

  return actions
}

/** The two negative outcomes have to say why. → D6 */
const NEEDS_COMMENT: TransitionAction[] = ['request_changes', 'reject']

function TransitionControls({ entry, onDone }: { entry: TermEntry; onDone: () => void }) {
  const { t } = useI18n()
  const { can } = useSession()
  const [comment, setComment] = useState('')
  const [error, setError] = useState<unknown>(null)
  const [busy, setBusy] = useState(false)

  const actions = availableActions(entry.status, can)
  if (actions.length === 0) return null

  async function run(action: TransitionAction) {
    setError(null)
    setBusy(true)
    try {
      await api.transitionTerm(entry.id, entry.version, action, comment || undefined)
      setComment('')
      onDone()
    } catch (failure) {
      // The backend answers in English. For the refusals the UI can
      // anticipate — a missing reason, an entry that changed since it was
      // loaded — it says so in the user's language; everything else falls through to the backend's wording, which is
      // specific enough to be worth showing. See the note in STRUCTURE.md.
      if (
        failure instanceof ApiError &&
        failure.status === 422 &&
        NEEDS_COMMENT.includes(action)
      ) {
        setError(new ApiError(422, t.workflow.commentRequired))
      } else if (failure instanceof ApiError && failure.status === 409) {
        setError(new ApiError(409, t.workflow.changedMeanwhile))
      } else {
        setError(failure)
      }
    } finally {
      setBusy(false)
    }
  }

  const needsComment = actions.some((action) => NEEDS_COMMENT.includes(action))

  return (
    <div className="stack stack--tight">
      {needsComment && (
        <label>
          {t.workflow.commentLabel}
          <textarea
            value={comment}
            rows={2}
            onChange={(event) => setComment(event.target.value)}
          />
          <span className="muted small">{t.workflow.commentRequired}</span>
        </label>
      )}

      <div className="row">
        {actions.map((action) => (
          <button
            key={action}
            type="button"
            className={`button ${action === 'reject' ? 'button--danger' : ''}`}
            disabled={busy}
            onClick={() => void run(action)}
          >
            {t.workflow[action]}
          </button>
        ))}
      </div>

      <ErrorMessage error={error} />
    </div>
  )
}

/** A designation with what is known about it: grammar as a compact
 *  annotation, the usage note in full. Forbidden ones are struck through so
 *  nobody copies them by accident. → D20 */
function DesignationText({ item }: { item: Designation }) {
  const { t } = useI18n()
  const d = t.designation
  const grammar = [
    item.term_type && d.termTypes[item.term_type],
    item.part_of_speech && d.partsOfSpeech[item.part_of_speech],
    item.gender && d.genders[item.gender],
    item.number && d.numbers[item.number],
  ].filter(Boolean)

  return (
    <>
      <span className={item.usage_status === 'forbidden' ? 'nogo' : undefined}>{item.text}</span>
      {grammar.length > 0 && <span className="muted small"> ({grammar.join(', ')})</span>}
      {item.usage_note && <span className="designation-note small">{item.usage_note}</span>}
      {item.source && (
        <span className="muted small designation-note">
          {d.source}: {item.source}
        </span>
      )}
    </>
  )
}

function EntryPanel({ entry, onChanged }: { entry: TermEntry; onChanged: () => void }) {
  const { t } = useI18n()
  const groups = byUsage(entry.designations)
  const { can, user } = useSession()
  // Mirrors the backend: editors edit anything, a contributor their own draft.
  const mayEdit =
    can('editor') || (entry.created_by_id === user?.id && entry.status === 'draft')
  const [editing, setEditing] = useState(false)
  const [comments, setComments] = useState<Awaited<ReturnType<typeof api.termComments>>>([])
  const [history, setHistory] = useState<Awaited<ReturnType<typeof api.termHistory>>>([])

  useEffect(() => {
    api.termComments(entry.id).then(setComments).catch(() => setComments([]))
    // Editors and above only; a 403 for everyone else is expected, not an error.
    if (can('editor')) {
      api.termHistory(entry.id).then(setHistory).catch(() => setHistory([]))
    }
  }, [entry.id, entry.version, entry.status, can])

  if (editing) {
    return (
      <EntryEditor
        entry={entry}
        onCancel={() => setEditing(false)}
        onSaved={() => {
          setEditing(false)
          onChanged()
        }}
      />
    )
  }

  return (
    <article className="panel">
      <header className="row row--spread">
        <h3>
          <span className="panel__lang">{entry.language_code.toUpperCase()}</span>{' '}
          {groups.preferred[0] ? <DesignationText item={groups.preferred[0]} /> : entry.term}
        </h3>
        <div className="row">
          <StatusBadge status={entry.status} />
          {entry.origin !== 'manual' && (
            <span className="badge badge--origin">
              {entry.origin === 'ai' ? t.entry.originAi : t.entry.originImport}
            </span>
          )}
          {mayEdit && (
            <button type="button" className="button button--quiet" onClick={() => setEditing(true)}>
              {t.entry.edit}
            </button>
          )}
        </div>
      </header>

      <dl className="fields">
        <dt>{t.entry.assignee}</dt>
        <dd>
          <Assignment entry={entry} onChanged={onChanged} />
        </dd>

        <dt>{t.entry.definition}</dt>
        <dd>{entry.definition || <span className="muted">{t.entry.noDefinition}</span>}</dd>

        {(['admitted', 'deprecated', 'forbidden'] as const).map((usage) => {
          const items = groups[usage]
          if (items.length === 0) return null
          return (
            <Fragment key={usage}>
              <dt>{t.designation.groups[usage]}</dt>
              <dd>
                <ul className="designation-list">
                  {items.map((item) => (
                    <li key={item.id}>
                      <DesignationText item={item} />
                    </li>
                  ))}
                </ul>
              </dd>
            </Fragment>
          )
        })}

        {entry.context_example && (
          <>
            <dt>{t.entry.contextExample}</dt>
            <dd>{entry.context_example}</dd>
          </>
        )}

        {entry.source && (
          <>
            <dt>{t.entry.source}</dt>
            <dd>{entry.source}</dd>
          </>
        )}

        {entry.notes !== null && (
          <>
            <dt>{t.entry.notes}</dt>
            <dd className="notes">{entry.notes}</dd>
          </>
        )}
      </dl>

      <TransitionControls entry={entry} onDone={onChanged} />

      <details>
        <summary>{t.workflow.comments}</summary>
        {comments.length === 0 ? (
          <p className="muted small">{t.workflow.noComments}</p>
        ) : (
          <ul className="timeline">
            {comments.map((comment) => (
              <li key={comment.id}>
                <span className="muted small">
                  {new Date(comment.created_at).toLocaleString()}
                  {comment.transition ? ` · ${comment.transition}` : ''}
                </span>
                <p>{comment.body}</p>
              </li>
            ))}
          </ul>
        )}
      </details>

      {can('editor') && (
        <details>
          <summary>{t.workflow.history}</summary>
          {history.length === 0 ? (
            <p className="muted small">{t.workflow.noHistory}</p>
          ) : (
            <ul className="timeline">
              {history.map((change) => (
                <li key={change.id}>
                  <span className="muted small">
                    {new Date(change.changed_at).toLocaleString()}
                  </span>
                  <p>
                    {change.field === 'created' ? (
                      t.workflow.created
                    ) : (
                      <>
                        <strong>{change.field}</strong> {t.workflow.changedFrom}{' '}
                        <em>{change.old_value ?? t.common.none}</em> {t.workflow.changedTo}{' '}
                        <em>{change.new_value ?? t.common.none}</em>
                      </>
                    )}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </details>
      )}
    </article>
  )
}

/** One page per concept: following a link to another concept starts afresh,
 *  with none of the previous one's open forms. */
export function ConceptDetail() {
  const { id } = useParams<{ id: string }>()
  return id ? <ConceptPage key={id} id={id} /> : null
}

function ConceptPage({ id }: { id: string }) {
  const { t, locale } = useI18n()
  const { can } = useSession()
  const [concept, setConcept] = useState<Concept | null>(null)
  const [error, setError] = useState<unknown>(null)
  const [loading, setLoading] = useState(true)
  const [addingLanguage, setAddingLanguage] = useState(false)
  const [retiring, setRetiring] = useState(false)
  const [editingDomains, setEditingDomains] = useState(false)
  // The successor of a retired concept, so the page can name it instead of
  // showing its id.
  const [successor, setSuccessor] = useState<Concept | null>(null)

  // Only the latest answer counts; reloads after two quick steps may
  // overtake each other.
  const latest = useRef(0)

  // `loading` is only about the first load. After a step on one entry the
  // page stays while it refreshes: taking it down would discard what is
  // being typed into the form of another entry.
  const load = useCallback(async () => {
    const request = ++latest.current
    try {
      const loaded = await api.getConcept(id)
      const next = loaded.superseded_by_id
        ? await api.getConcept(loaded.superseded_by_id).catch(() => null)
        : null
      if (request !== latest.current) return
      setConcept(loaded)
      setSuccessor(next)
      setError(null)
    } catch (failure) {
      if (request === latest.current) setError(failure)
    } finally {
      if (request === latest.current) setLoading(false)
    }
  }, [id])

  useEffect(() => {
    void load()
  }, [load])

  if (loading) return <Loading />

  if (error instanceof ApiError && error.status === 404) {
    return (
      <div className="stack">
        <p className="muted">{t.concept.notFound}</p>
        <Link to="/">{t.concept.back}</Link>
      </div>
    )
  }

  if (!concept) return <ErrorMessage error={error} />

  return (
    <div className="stack">
      <Link to="/" className="muted small">
        ← {t.concept.back}
      </Link>

      <div className="row row--spread">
        <h1 className="row">
          {conceptTitle(concept.term_entries, locale) ?? t.list.concept}
          <StatusBadge status={concept.status} />
          <LifecycleBadge lifecycle={concept.lifecycle} />
        </h1>

        {can('editor') && (
          <div className="row">
            {concept.lifecycle === 'active' ? (
              <button
                type="button"
                className="button button--quiet"
                onClick={() => setRetiring(true)}
                disabled={retiring}
              >
                {t.concept.deprecate}
              </button>
            ) : (
              <button
                type="button"
                className="button button--quiet"
                onClick={() => api.reactivateConcept(concept.id).then(load)}
              >
                {t.concept.reactivate}
              </button>
            )}
          </div>
        )}
      </div>

      {retiring && (
        <RetireDialog
          concept={concept}
          onCancel={() => setRetiring(false)}
          onDone={() => {
            setRetiring(false)
            void load()
          }}
        />
      )}

      <p className="muted small">{t.concept.rollupHint}</p>

      <p>
        <strong>{t.concept.domains}:</strong>{' '}
        {concept.domains.length > 0
          ? concept.domains.map((domain) => domain.name).join(', ')
          : t.concept.noDomains}
        {can('editor') && !editingDomains && (
          <>
            {' '}
            <button
              type="button"
              className="button button--quiet"
              onClick={() => setEditingDomains(true)}
            >
              {t.concept.editDomains}
            </button>
          </>
        )}
      </p>
      {editingDomains && (
        <DomainEditor
          concept={concept}
          onCancel={() => setEditingDomains(false)}
          onSaved={() => {
            setEditingDomains(false)
            void load()
          }}
        />
      )}

      {concept.superseded_by_id && (
        <p>
          <strong>{t.concept.supersededBy}:</strong>{' '}
          <Link to={`/concepts/${concept.superseded_by_id}`}>
            {(successor && conceptTitle(successor.term_entries, locale)) ?? t.list.concept}
          </Link>
        </p>
      )}

      <ErrorMessage error={error} />

      <h2>{t.concept.entries}</h2>
      {concept.term_entries.map((entry) => (
        <EntryPanel key={entry.id} entry={entry} onChanged={load} />
      ))}

      {can('contributor') &&
        (addingLanguage ? (
          <EntryEditor
            conceptId={concept.id}
            existingLanguages={concept.term_entries.map((entry) => entry.language_code)}
            onCancel={() => setAddingLanguage(false)}
            onSaved={() => {
              setAddingLanguage(false)
              void load()
            }}
          />
        ) : (
          <div>
            <button type="button" className="button" onClick={() => setAddingLanguage(true)}>
              {t.concept.addLanguage}
            </button>
          </div>
        ))}
    </div>
  )
}

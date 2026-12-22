import { useState, type FormEvent } from 'react'

import { ApiError, api } from '../api/client'
import type { DesignationFields, TermEntry } from '../api/types'
import { useSession } from '../auth/SessionContext'
import { DesignationList } from '../components/DesignationList'
import { DuplicateHint } from '../components/DuplicateHint'
import { LanguageSelect } from '../components/LanguageSelect'
import { availableLanguages } from '../workspace/languages'
import { useWorkspace } from '../workspace/useWorkspace'
import { ErrorMessage } from '../components/Feedback'
import { useI18n } from '../i18n'
import { useUnsaved } from '../unsaved'
import {
  checkDesignations,
  emptyDesignation,
  fromStored,
  toPayload,
  type DesignationProblem,
} from './designations'

interface Props {
  /** Given when editing an existing entry. */
  entry?: TermEntry
  /** Given when adding a language to a concept. */
  conceptId?: string
  /** Languages the concept already has, left out of the choice. */
  existingLanguages?: string[]
  onCancel: () => void
  onSaved: () => void
}

export function EntryEditor({ entry, conceptId, existingLanguages = [], onCancel, onSaved }: Props) {
  const { t } = useI18n()
  const { can } = useSession()
  const [languageCode, setLanguageCode] = useState(entry?.language_code ?? '')
  const workspace = useWorkspace()
  const [designations, setDesignations] = useState<DesignationFields[]>(() =>
    entry ? fromStored(entry.designations) : [emptyDesignation('preferred')],
  )
  const [definition, setDefinition] = useState(entry?.definition ?? '')
  const [contextExample, setContextExample] = useState(entry?.context_example ?? '')
  const [source, setSource] = useState(entry?.source ?? '')
  const [notes, setNotes] = useState(entry?.notes ?? '')
  const [error, setError] = useState<unknown>(null)
  const [problem, setProblem] = useState<DesignationProblem | null>(null)
  const [busy, setBusy] = useState(false)
  // The version these fields were filled from. The page may reload the entry
  // while this form stays open; saving with the newer version would then
  // overwrite changes nobody here has seen. → D4
  const [version] = useState(entry?.version)

  const content = JSON.stringify([designations, definition, contextExample, source, notes])
  const [initialContent] = useState(content)
  const release = useUnsaved(content !== initialContent)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)

    const found = checkDesignations(designations)
    setProblem(found)
    if (found) return
    setBusy(true)

    const fields = {
      designations: toPayload(designations),
      definition: definition || null,
      context_example: contextExample || null,
      source: source || null,
      // Only send notes when the role may see them — otherwise a viewer's
      // blanked null would wipe what an editor wrote. → D18
      ...(can('editor') ? { notes: notes || null } : {}),
    }

    try {
      if (entry && version !== undefined) {
        // The version travels along so a stale edit is refused. → D4
        await api.updateTerm(entry.id, version, fields)
      } else if (conceptId) {
        await api.addTerm(conceptId, { language_code: languageCode.trim().toLowerCase(), ...fields })
      }
      release()
      onSaved()
    } catch (failure) {
      setError(failure)
    } finally {
      setBusy(false)
    }
  }

  const conflict = error instanceof ApiError && error.isConflict

  return (
    <form className="panel stack" onSubmit={submit}>
      {!entry && (
        <label>
          {t.common.language}
          <LanguageSelect
            value={languageCode}
            onChange={setLanguageCode}
            languages={availableLanguages(workspace?.languages ?? [], existingLanguages)}
            required
          />
        </label>
      )}

      <DesignationList value={designations} onChange={setDesignations} />
      <DuplicateHint
        text={designations.find((item) => item.usage_status === 'preferred')?.text ?? ''}
        language={entry?.language_code ?? languageCode.trim().toLowerCase()}
        excludeTermId={entry?.id}
      />

      <label>
        {t.entry.definition}
        <textarea
          value={definition}
          rows={3}
          onChange={(event) => setDefinition(event.target.value)}
        />
      </label>

      <label>
        {t.entry.contextExample}
        <input
          value={contextExample}
          onChange={(event) => setContextExample(event.target.value)}
        />
      </label>

      <label>
        {t.entry.source}
        <input value={source} onChange={(event) => setSource(event.target.value)} />
      </label>

      {can('editor') && (
        <label>
          {t.entry.notes}
          <textarea value={notes} rows={2} onChange={(event) => setNotes(event.target.value)} />
          <span className="muted small">{t.entry.notesHint}</span>
        </label>
      )}

      {problem ? (
        <p className="error" role="alert">
          {t.designation.problems[problem]}
        </p>
      ) : conflict ? (
        <p className="error" role="alert">
          {t.entry.savedConflict}
        </p>
      ) : (
        <ErrorMessage error={error} />
      )}

      <div className="row">
        <button type="submit" className="button" disabled={busy}>
          {t.common.save}
        </button>
        <button type="button" className="button button--quiet" onClick={onCancel}>
          {t.common.cancel}
        </button>
      </div>
    </form>
  )
}

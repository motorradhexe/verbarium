import { useEffect, useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router'

import { api } from '../api/client'
import type { DesignationFields, Domain } from '../api/types'
import { DesignationList } from '../components/DesignationList'
import { DuplicateHint } from '../components/DuplicateHint'
import { LanguageSelect } from '../components/LanguageSelect'
import { useWorkspace } from '../workspace/useWorkspace'
import { ErrorMessage } from '../components/Feedback'
import { useI18n } from '../i18n'
import { useUnsaved } from '../unsaved'
import {
  checkDesignations,
  emptyDesignation,
  toPayload,
  type DesignationProblem,
} from './designations'

/** Creating a concept and its first entry in one step.
 *
 *  A concept with no term is not something anyone wants on purpose, and the
 *  backend accepts both in a single call.
 */
export function NewConcept() {
  const { t } = useI18n()
  const navigate = useNavigate()
  const [domains, setDomains] = useState<Domain[]>([])
  const [domainId, setDomainId] = useState('')
  const [languageCode, setLanguageCode] = useState('')
  const [designations, setDesignations] = useState<DesignationFields[]>([
    emptyDesignation('preferred'),
  ])
  const [definition, setDefinition] = useState('')
  const [error, setError] = useState<unknown>(null)
  const [problem, setProblem] = useState<DesignationProblem | null>(null)
  const [busy, setBusy] = useState(false)
  const workspace = useWorkspace()
  const release = useUnsaved(
    definition !== '' || designations.some((item) => item.text.trim() !== ''),
  )

  useEffect(() => {
    api.listDomains().then(setDomains).catch(() => setDomains([]))
  }, [])

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    const found = checkDesignations(designations)
    setProblem(found)
    if (found) return
    setBusy(true)
    try {
      const concept = await api.createConcept({
        domain_ids: domainId ? [domainId] : [],
        terms: [
          {
            language_code: languageCode.trim().toLowerCase(),
            designations: toPayload(designations),
            definition: definition || null,
          },
        ],
      })
      release()
      navigate(`/concepts/${concept.id}`)
    } catch (failure) {
      setError(failure)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="narrow">
      <h1>{t.list.newConcept}</h1>

      <form className="stack" onSubmit={submit}>
        <label>
          {t.common.language}
          <LanguageSelect
            value={languageCode}
            onChange={setLanguageCode}
            languages={workspace?.languages ?? []}
            required
          />
        </label>

        <DesignationList value={designations} onChange={setDesignations} />
        <DuplicateHint
          text={designations.find((item) => item.usage_status === 'preferred')?.text ?? ''}
          language={languageCode.trim().toLowerCase()}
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
          {t.list.domain}
          <select value={domainId} onChange={(event) => setDomainId(event.target.value)}>
            <option value="">{t.common.none}</option>
            {domains.map((domain) => (
              <option key={domain.id} value={domain.id}>
                {domain.name}
              </option>
            ))}
          </select>
        </label>

        {problem ? (
          <p className="error" role="alert">
            {t.designation.problems[problem]}
          </p>
        ) : (
          <ErrorMessage error={error} />
        )}

        <div className="row">
          <button type="submit" className="button" disabled={busy}>
            {t.common.save}
          </button>
          <button type="button" className="button button--quiet" onClick={() => navigate('/')}>
            {t.common.cancel}
          </button>
        </div>
      </form>
    </div>
  )
}

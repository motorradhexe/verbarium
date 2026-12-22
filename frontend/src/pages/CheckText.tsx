import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'

import { api } from '../api/client'
import type { Finding } from '../api/types'
import { ErrorMessage } from '../components/Feedback'
import { LanguageSelect } from '../components/LanguageSelect'
import { useI18n } from '../i18n'
import { useWorkspace } from '../workspace/useWorkspace'
import { toSegments } from './checkSegments'

/** Finds wording in a text that the approved terminology rules out. → D21 */
export function CheckText() {
  const { t } = useI18n()
  const workspace = useWorkspace()
  const [chosen, setChosen] = useState('')
  const [text, setText] = useState('')
  // Kept with its text: the findings are positions in what was checked, not
  // in what has been typed since.
  const [result, setResult] = useState<{ text: string; findings: Finding[] } | null>(null)
  const [error, setError] = useState<unknown>(null)
  const [busy, setBusy] = useState(false)

  const language = chosen || workspace?.languages[0]?.code || ''

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError(null)
    try {
      setResult({ text, findings: (await api.checkText(text, language)).findings })
    } catch (failure) {
      setResult(null)
      setError(failure)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="stack">
      <div>
        <h1>{t.check.title}</h1>
        <p className="muted">{t.check.intro}</p>
      </div>

      <form className="stack" onSubmit={submit}>
        <label className="inline-field">
          {t.common.language}
          <LanguageSelect
            value={language}
            onChange={setChosen}
            languages={workspace?.languages ?? []}
            required
          />
        </label>
        <label>
          {t.check.text}
          <textarea
            value={text}
            rows={10}
            required
            maxLength={100_000}
            onChange={(event) => setText(event.target.value)}
          />
        </label>
        <div>
          <button type="submit" className="button" disabled={busy}>
            {t.check.submit}
          </button>
        </div>
      </form>

      <ErrorMessage error={error} />

      {result && (
        <section className="stack" aria-live="polite">
          <h2>
            {result.findings.length === 0
              ? t.check.nothing
              : `${t.check.findings}: ${result.findings.length}`}
          </h2>
          {result.findings.length === 0 && <p className="muted">{t.check.nothingHint}</p>}

          {result.findings.length > 0 && (
            <>
              <div className="panel checked-text">
                {toSegments(result.text, result.findings).map((segment, index) =>
                  segment.finding ? (
                    <mark key={index} className={`mark--${segment.finding.reason}`}>
                      {segment.text}
                    </mark>
                  ) : (
                    <span key={index}>{segment.text}</span>
                  ),
                )}
              </div>

              <div className="table-scroll">
                <table className="table">
                  <thead>
                    <tr>
                      <th>{t.check.found}</th>
                      <th>{t.check.reason}</th>
                      <th>{t.check.replacement}</th>
                      <th>{t.check.hint}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.findings.map((finding) => (
                      <tr key={finding.start}>
                        <td>
                          <Link to={`/concepts/${finding.concept_id}`} target="_blank">
                            {finding.text}
                          </Link>
                        </td>
                        <td>{t.check.reasons[finding.reason]}</td>
                        <td>
                          {finding.replacement ? (
                            <strong>{finding.replacement}</strong>
                          ) : (
                            <span className="muted">{t.check.noReplacement}</span>
                          )}
                        </td>
                        <td className="small">
                          {finding.usage_note}
                          {finding.allowed_elsewhere && (
                            <p className="muted">{t.check.allowedElsewhere}</p>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </section>
      )}
    </div>
  )
}

import { useEffect, useRef, useState, type ChangeEvent } from 'react'
import { Link } from 'react-router'

import { api } from '../api/client'
import type { ImportOptions, ImportResult, ImportTargetStatus } from '../api/types'
import { useSession } from '../auth/SessionContext'
import { ErrorMessage, Loading } from '../components/Feedback'
import { LanguageSelect } from '../components/LanguageSelect'
import { useI18n } from '../i18n'
import { useWorkspace } from '../workspace/useWorkspace'
import { decodeCsv, targetGroups } from './csvFile'

/** Adding concepts from a CSV file. → D11
 *
 *  Every choice is answered by a dry run on the server, so the numbers on
 *  screen are what the import will do and not a guess of the browser. */
export function ImportCsv() {
  const { t, locale } = useI18n()
  const { can } = useSession()
  const workspace = useWorkspace()

  const [file, setFile] = useState<{ name: string; content: string } | null>(null)
  const [mapping, setMapping] = useState<(string | null)[] | null>(null)
  const [language, setLanguage] = useState('')
  const [status, setStatus] = useState<ImportTargetStatus>('proposed')
  const [skipDuplicates, setSkipDuplicates] = useState(true)
  const [skipInvalid, setSkipInvalid] = useState(false)

  const [preview, setPreview] = useState<ImportResult | null>(null)
  const [done, setDone] = useState<ImportResult | null>(null)
  const [error, setError] = useState<unknown>(null)
  const [checking, setChecking] = useState(false)
  const [importing, setImporting] = useState(false)
  // Only the answer to the latest choice may be shown.
  const latest = useRef(0)

  const texts = t.importCsv
  const groups = targetGroups(workspace?.languages ?? [], locale, t)

  function options(current: { name: string; content: string }): ImportOptions {
    return {
      content: current.content,
      mapping,
      default_language: language || null,
      target_status: status,
      skip_duplicates: skipDuplicates,
      skip_invalid: skipInvalid,
    }
  }

  useEffect(() => {
    if (!file) return
    const request = ++latest.current
    setChecking(true)
    setError(null)
    api
      .importCsv({ ...options(file), dry_run: true })
      .then((result) => request === latest.current && setPreview(result))
      .catch((failure) => {
        if (request !== latest.current) return
        setPreview(null)
        setError(failure)
      })
      .finally(() => request === latest.current && setChecking(false))
    // `skipInvalid` changes nothing in a dry run.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [file, mapping, language, status, skipDuplicates])

  async function choose(event: ChangeEvent<HTMLInputElement>) {
    const chosen = event.target.files?.[0]
    if (!chosen) return
    const content = decodeCsv(new Uint8Array(await chosen.arrayBuffer()))
    setDone(null)
    setPreview(null)
    setMapping(null)
    setSkipInvalid(false)
    setFile({ name: chosen.name, content })
  }

  async function run() {
    if (!file) return
    setImporting(true)
    setError(null)
    try {
      setDone(await api.importCsv({ ...options(file), dry_run: false }))
      setFile(null)
      setPreview(null)
    } catch (failure) {
      setError(failure)
    } finally {
      setImporting(false)
    }
  }

  if (!can('editor')) return <ErrorMessage error={t.errors.forbidden} />

  const ready =
    preview !== null &&
    preview.problem === null &&
    preview.concepts > 0 &&
    (preview.error_count === 0 || skipInvalid)

  return (
    <div className="stack">
      <div>
        <h1>{texts.title}</h1>
        <p className="muted">{texts.intro}</p>
      </div>

      {done && (
        <p className="notice" role="status">
          {texts.done
            .replace('{concepts}', String(done.concepts))
            .replace('{entries}', String(done.entries))}{' '}
          <Link to="/">{t.nav.terms}</Link>
        </p>
      )}

      <label>
        {texts.file}
        <input
          // A fresh input after an import, so the same file can be chosen again.
          key={done ? 'done' : 'open'}
          type="file"
          accept=".csv,.tsv,.txt,text/csv"
          disabled={importing}
          onChange={(event) => void choose(event)}
        />
      </label>

      <ErrorMessage error={error} />
      {checking && !preview && <Loading />}

      {file && preview && (
        <fieldset disabled={importing} className="import">
          <legend>{file.name}</legend>

          {preview.columns.length > 0 && (
            <>
              <h2>{texts.columns}</h2>
              <p className="muted small">{texts.columnsHint}</p>
              <div className="table-scroll">
                <table className="table">
                  <thead>
                    <tr>
                      <th>{texts.column}</th>
                      <th>{texts.samples}</th>
                      <th>{texts.target}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {preview.columns.map((column, index) => (
                      <tr key={index}>
                        <td>{column.header || t.common.none}</td>
                        <td className="muted small">{column.samples.join(' · ')}</td>
                        <td>
                          <select
                            aria-label={`${texts.target}: ${column.header}`}
                            value={column.target ?? ''}
                            onChange={(event) =>
                              setMapping(
                                preview.columns.map((other, at) =>
                                  at === index ? event.target.value || null : other.target,
                                ),
                              )
                            }
                          >
                            <option value="">{texts.ignore}</option>
                            {groups.map((group) => (
                              <optgroup key={group.label} label={group.label}>
                                {group.options.map((option) => (
                                  <option key={option.value} value={option.value}>
                                    {option.label}
                                  </option>
                                ))}
                              </optgroup>
                            ))}
                          </select>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}

          <label className="inline-field">
            {texts.defaultLanguage}
            <LanguageSelect
              value={language}
              onChange={setLanguage}
              languages={workspace?.languages ?? []}
              allowEmpty
            />
          </label>

          <label className="inline-field">
            {texts.targetStatus}
            <select
              value={status}
              onChange={(event) => setStatus(event.target.value as ImportTargetStatus)}
            >
              <option value="proposed">{texts.statuses.proposed}</option>
              <option value="draft">{texts.statuses.draft}</option>
              {can('approver') && <option value="approved">{texts.statuses.approved}</option>}
            </select>
          </label>

          <label className="filters__check">
            <input
              type="checkbox"
              checked={skipDuplicates}
              onChange={(event) => setSkipDuplicates(event.target.checked)}
            />
            {texts.skipDuplicates}
          </label>

          {preview.problem ? (
            <p className="error" role="alert">
              {texts.problems[preview.problem]}
            </p>
          ) : (
            <Outcome preview={preview} />
          )}

          {preview.error_count > 0 && preview.concepts > 0 && (
            <label className="filters__check">
              <input
                type="checkbox"
                checked={skipInvalid}
                onChange={(event) => setSkipInvalid(event.target.checked)}
              />
              {texts.skipInvalid}
            </label>
          )}

          <div className="row">
            <button
              type="button"
              className="button"
              disabled={!ready || checking || importing}
              onClick={() => void run()}
            >
              {texts.run.replace('{concepts}', String(preview.concepts))}
            </button>
            {importing && <span role="status">{texts.running}</span>}
          </div>
        </fieldset>
      )}
    </div>
  )
}

/** What the import would add, leave out, and stumble over. */
function Outcome({ preview }: { preview: ImportResult }) {
  const { t } = useI18n()
  const texts = t.importCsv

  return (
    <div className="stack stack--tight" aria-live="polite">
      <h2>{texts.outcome}</h2>
      <ul className="outcome">
        <li>
          {texts.adds
            .replace('{concepts}', String(preview.concepts))
            .replace('{entries}', String(preview.entries))}
        </li>
        {preview.new_domains.length > 0 && (
          <li>
            {texts.newDomains} {preview.new_domains.join(', ')}
          </li>
        )}
        {preview.held_back > 0 && (
          <li>{texts.heldBack.replace('{count}', String(preview.held_back))}</li>
        )}
      </ul>

      {preview.duplicate_count > 0 && (
        <details>
          <summary>
            {texts.duplicates}: {preview.duplicate_count}
          </summary>
          <ul>
            {preview.duplicates.map((item) => (
              <li key={item.row}>
                {texts.row} {item.row}: {item.language_code.toUpperCase()} ·{' '}
                {item.concept_id ? (
                  <Link to={`/concepts/${item.concept_id}`} target="_blank">
                    {item.term}
                  </Link>
                ) : (
                  `${item.term} (${texts.twiceInFile})`
                )}
              </li>
            ))}
          </ul>
          {preview.duplicate_count > preview.duplicates.length && <p>…</p>}
        </details>
      )}

      {preview.error_count > 0 && (
        <div className="error" role="alert">
          <strong>
            {texts.errors}: {preview.error_count}
          </strong>
          <ul>
            {preview.errors.map((item, index) => (
              <li key={index}>
                {texts.row} {item.row}: {texts.errorCodes[item.code]}
                {item.value && ` "${item.value}"`}
              </li>
            ))}
          </ul>
          {preview.error_count > preview.errors.length && <p>…</p>}
        </div>
      )}
    </div>
  )
}

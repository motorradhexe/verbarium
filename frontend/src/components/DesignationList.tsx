import type {
  DesignationFields,
  Gender,
  GrammaticalNumber,
  PartOfSpeech,
  TermType,
} from '../api/types'
import {
  GENDERS,
  NUMBERS,
  PARTS_OF_SPEECH,
  TERM_TYPES,
  USAGE_STATUSES,
} from '../api/types'
import { useI18n } from '../i18n'
import { emptyDesignation } from '../pages/designations'

interface Props {
  value: DesignationFields[]
  onChange: (next: DesignationFields[]) => void
}

/** Edits an entry's designations: one row each, details folded away. → D20
 *
 *  Grammar and notes are optional and most designations never need them, so
 *  they sit in a native <details> — keyboard- and screen-reader-friendly
 *  without any code.
 */
export function DesignationList({ value, onChange }: Props) {
  const { t } = useI18n()
  const d = t.designation

  function update(index: number, changes: Partial<DesignationFields>) {
    onChange(value.map((item, position) => (position === index ? { ...item, ...changes } : item)))
  }

  function remove(index: number) {
    onChange(value.filter((_, position) => position !== index))
  }

  function moveUp(index: number) {
    if (index === 0) return
    const next = [...value]
    ;[next[index - 1], next[index]] = [next[index], next[index - 1]]
    onChange(next)
  }

  /** Select value for an optional enum: "" stands for "not set". */
  function optional<T extends string>(raw: string): T | null {
    return raw === '' ? null : (raw as T)
  }

  return (
    <fieldset className="designations">
      <legend>{d.title}</legend>
      <p className="muted small">{d.hint}</p>

      {value.map((item, index) => (
        <div key={index} className={`designation designation--${item.usage_status}`}>
          <div className="designation__main">
            <label>
              <span className="visually-hidden">{d.text}</span>
              <input
                value={item.text}
                required
                aria-label={d.text}
                onChange={(event) => update(index, { text: event.target.value })}
              />
            </label>
            <label>
              <span className="visually-hidden">{d.usageStatus}</span>
              <select
                value={item.usage_status}
                aria-label={d.usageStatus}
                onChange={(event) =>
                  update(index, {
                    usage_status: event.target.value as DesignationFields['usage_status'],
                  })
                }
              >
                {USAGE_STATUSES.map((status) => (
                  <option key={status} value={status}>
                    {d.status[status]}
                  </option>
                ))}
              </select>
            </label>
            <button
              type="button"
              className="button button--quiet"
              disabled={index === 0}
              onClick={() => moveUp(index)}
              aria-label={`${d.moveUp}: ${item.text}`}
            >
              ↑
            </button>
            <button
              type="button"
              className="button button--quiet"
              disabled={value.length === 1}
              onClick={() => remove(index)}
            >
              {d.remove}
            </button>
          </div>

          <details className="designation__details">
            <summary>{d.details}</summary>
            <div className="designation__grid">
              <label>
                {d.termType}
                <select
                  value={item.term_type ?? ''}
                  onChange={(event) => update(index, { term_type: optional<TermType>(event.target.value) })}
                >
                  <option value="">{d.unset}</option>
                  {TERM_TYPES.map((type) => (
                    <option key={type} value={type}>
                      {d.termTypes[type]}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                {d.partOfSpeech}
                <select
                  value={item.part_of_speech ?? ''}
                  onChange={(event) =>
                    update(index, { part_of_speech: optional<PartOfSpeech>(event.target.value) })
                  }
                >
                  <option value="">{d.unset}</option>
                  {PARTS_OF_SPEECH.map((pos) => (
                    <option key={pos} value={pos}>
                      {d.partsOfSpeech[pos]}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                {d.gender}
                <select
                  value={item.gender ?? ''}
                  onChange={(event) => update(index, { gender: optional<Gender>(event.target.value) })}
                >
                  <option value="">{d.unset}</option>
                  {GENDERS.map((gender) => (
                    <option key={gender} value={gender}>
                      {d.genders[gender]}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                {d.number}
                <select
                  value={item.number ?? ''}
                  onChange={(event) => update(index, { number: optional<GrammaticalNumber>(event.target.value) })}
                >
                  <option value="">{d.unset}</option>
                  {NUMBERS.map((number) => (
                    <option key={number} value={number}>
                      {d.numbers[number]}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <label>
              {d.usageNote}
              <textarea
                value={item.usage_note ?? ''}
                rows={2}
                onChange={(event) => update(index, { usage_note: event.target.value })}
              />
              <span className="muted small">{d.usageNoteHint}</span>
            </label>
            <label>
              {d.source}
              <input
                value={item.source ?? ''}
                onChange={(event) => update(index, { source: event.target.value })}
              />
            </label>
          </details>
        </div>
      ))}

      <button
        type="button"
        className="button button--quiet"
        onClick={() => onChange([...value, emptyDesignation()])}
      >
        + {d.add}
      </button>
    </fieldset>
  )
}

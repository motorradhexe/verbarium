import { useI18n } from '../i18n'

interface Props {
  offset: number
  pageSize: number
  total: number
  onChange: (offset: number) => void
}

/** Back, the range shown, and forward — for any list that comes in pages. */
export function Pager({ offset, pageSize, total, onChange }: Props) {
  const { t } = useI18n()

  return (
    <div className="row row--spread">
      <button
        type="button"
        className="button button--quiet"
        disabled={offset === 0}
        onClick={() => onChange(Math.max(0, offset - pageSize))}
      >
        {t.list.previous}
      </button>
      <span className="muted small">
        {offset + 1}–{Math.min(offset + pageSize, total)} {t.common.of} {total}
      </span>
      <button
        type="button"
        className="button button--quiet"
        disabled={offset + pageSize >= total}
        onClick={() => onChange(offset + pageSize)}
      >
        {t.list.next}
      </button>
    </div>
  )
}

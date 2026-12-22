import { useEffect, useRef } from 'react'

import { useI18n } from '../i18n'
import { Login } from '../pages/Login'

/** Signing in again on top of the page, so that whatever was being typed
 *  underneath is still there afterwards. */
export function SessionExpired() {
  const { t } = useI18n()
  const dialog = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const element = dialog.current
    element?.showModal()
    return () => element?.close()
  }, [])

  return (
    <dialog
      ref={dialog}
      className="dialog"
      aria-label={t.login.title}
      // Behind the dialog nothing works without a session.
      onCancel={(event) => event.preventDefault()}
    >
      <Login intro={t.login.expired} />
    </dialog>
  )
}

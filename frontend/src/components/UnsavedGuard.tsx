import { useContext, useEffect } from 'react'
import { useBlocker } from 'react-router'

import { useI18n } from '../i18n'
import { UnsavedContext } from '../unsaved'

/** Asks before unsaved text is lost, whether by following a link, going
 *  back, or closing the tab. Rendered once, for every form. */
export function UnsavedGuard() {
  const { t } = useI18n()
  const forms = useContext(UnsavedContext)

  const blocker = useBlocker(
    ({ currentLocation, nextLocation }) =>
      forms.any && currentLocation.pathname !== nextLocation.pathname,
  )

  useEffect(() => {
    if (blocker.state !== 'blocked') return
    if (window.confirm(t.common.discardUnsaved)) blocker.proceed()
    else blocker.reset()
  }, [blocker, t])

  useEffect(() => {
    // The browser shows its own wording here; it cannot be changed.
    const warn = (event: BeforeUnloadEvent) => {
      if (forms.any) event.preventDefault()
    }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [forms])

  return null
}

import { createContext, useCallback, useContext, useEffect, useId, useRef } from 'react'

/** Forms with text that is not saved yet.
 *
 *  A registry rather than one flag per page: several entries of a concept can
 *  be open for editing at once, while the router supports a single blocker,
 *  which `UnsavedGuard` holds for all of them. */
export class UnsavedForms {
  private readonly open = new Set<string>()

  set(id: string, dirty: boolean): void {
    if (dirty) this.open.add(id)
    else this.open.delete(id)
  }

  get any(): boolean {
    return this.open.size > 0
  }
}

export const UnsavedContext = createContext(new UnsavedForms())

/** Reports whether the calling form has unsaved text. Returns a function to
 *  call right before leaving on purpose — after saving, for instance. */
export function useUnsaved(dirty: boolean): () => void {
  const forms = useContext(UnsavedContext)
  const id = useId()
  const released = useRef(false)

  useEffect(() => {
    if (!released.current) forms.set(id, dirty)
    return () => forms.set(id, false)
  }, [forms, id, dirty])

  return useCallback(() => {
    released.current = true
    forms.set(id, false)
  }, [forms, id])
}

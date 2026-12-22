import { useEffect, useState } from 'react'

import { api } from '../api/client'
import type { Workspace } from '../api/types'

/** The workspace's name and content languages, loaded once and shared.
 *
 *  Several pages need the languages — term list columns, language pickers —
 *  and they change rarely, so one request serves them all. The admin page
 *  calls `reloadWorkspace` after a change. */
let cached: Promise<Workspace> | null = null
const listeners = new Set<(workspace: Workspace) => void>()

function load(): Promise<Workspace> {
  cached ??= api.workspace().catch((error) => {
    cached = null
    throw error
  })
  return cached
}

export async function reloadWorkspace(): Promise<Workspace> {
  cached = null
  const workspace = await load()
  for (const listener of listeners) listener(workspace)
  return workspace
}

export function useWorkspace(): Workspace | null {
  const [workspace, setWorkspace] = useState<Workspace | null>(null)

  useEffect(() => {
    let active = true
    load()
      .then((loaded) => active && setWorkspace(loaded))
      .catch(() => active && setWorkspace(null))
    listeners.add(setWorkspace)
    return () => {
      active = false
      listeners.delete(setWorkspace)
    }
  }, [])

  return workspace
}

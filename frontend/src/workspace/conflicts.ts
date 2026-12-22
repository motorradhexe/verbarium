import { ApiError } from '../api/client'

interface ConflictTexts {
  languageInUse: string
  domainInUse: string
  domainExists: string
}

/** Rewords the backend's 409 answers on the admin page in the reader's
 *  language. Anything else passes through for `ErrorMessage` to render. */
export function localiseConflict(error: unknown, texts: ConflictTexts): unknown {
  if (!(error instanceof ApiError) || error.status !== 409) return error
  const language = /^Language (\w+) is used by (\d+)/.exec(error.detail)
  if (language) {
    return texts.languageInUse.replace('{code}', language[1].toUpperCase()).replace('{count}', language[2])
  }
  const domain = /^(\d+) concepts? (?:is|are) filed under this domain/.exec(error.detail)
  if (domain) return texts.domainInUse.replace('{count}', domain[1])
  if (/^A domain with this name already exists/.test(error.detail)) return texts.domainExists
  return error
}

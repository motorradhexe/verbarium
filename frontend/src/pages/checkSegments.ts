import type { Finding } from '../api/types'

export interface Segment {
  text: string
  finding: Finding | null
}

/** Cuts the text at the findings, for highlighting.
 *
 *  The backend counts characters, JavaScript counts UTF-16 units: an emoji is
 *  one there and two here. Hence the array instead of `text.slice`. */
export function toSegments(text: string, findings: Finding[]): Segment[] {
  const characters = Array.from(text)
  const segments: Segment[] = []
  let at = 0
  for (const finding of findings) {
    if (finding.start > at) {
      segments.push({ text: characters.slice(at, finding.start).join(''), finding: null })
    }
    segments.push({ text: characters.slice(finding.start, finding.end).join(''), finding })
    at = finding.end
  }
  if (at < characters.length) segments.push({ text: characters.slice(at).join(''), finding: null })
  return segments
}

/** Mirrors the backend schemas. Kept by hand — the API is small enough that
 *  a generator would cost more than it saves. */

export type Role = 'viewer' | 'contributor' | 'editor' | 'reviewer' | 'approver' | 'admin'

export const ROLE_ORDER: Role[] = [
  'viewer',
  'contributor',
  'editor',
  'reviewer',
  'approver',
  'admin',
]

/** Roles are cumulative — an Approver can do everything an Editor can. */
export function canActAs(held: Role, required: Role): boolean {
  return ROLE_ORDER.indexOf(held) >= ROLE_ORDER.indexOf(required)
}

export type TermStatus = 'draft' | 'proposed' | 'in_review' | 'approved' | 'rejected'
export type Lifecycle = 'active' | 'deprecated'
export type Origin = 'manual' | 'ai' | 'import'
export type TransitionAction =
  | 'submit'
  | 'start_review'
  | 'request_changes'
  | 'approve'
  | 'reject'

export interface UserProfile {
  id: string
  email: string
  display_name: string
  role: Role
  is_active: boolean
  created_at: string
}

/** How a designation may be used. Exactly one per entry is preferred. → D20 */
export type UsageStatus = 'preferred' | 'admitted' | 'deprecated' | 'forbidden'
export const USAGE_STATUSES: UsageStatus[] = ['preferred', 'admitted', 'deprecated', 'forbidden']

export type TermType = 'full_form' | 'abbreviation' | 'acronym' | 'short_form'
export const TERM_TYPES: TermType[] = ['full_form', 'abbreviation', 'acronym', 'short_form']

export type PartOfSpeech = 'noun' | 'verb' | 'adjective' | 'adverb' | 'other'
export const PARTS_OF_SPEECH: PartOfSpeech[] = ['noun', 'verb', 'adjective', 'adverb', 'other']

export type Gender = 'masculine' | 'feminine' | 'neuter' | 'common'
export const GENDERS: Gender[] = ['masculine', 'feminine', 'neuter', 'common']

export type GrammaticalNumber = 'singular' | 'plural'
export const NUMBERS: GrammaticalNumber[] = ['singular', 'plural']

/** One way of naming the concept, with its own data. → D20 */
export interface DesignationFields {
  text: string
  usage_status: UsageStatus
  usage_note: string | null
  term_type: TermType | null
  part_of_speech: PartOfSpeech | null
  gender: Gender | null
  number: GrammaticalNumber | null
  source: string | null
}

export interface Designation extends DesignationFields {
  id: string
}

export interface TermEntry {
  id: string
  concept_id: string
  language_code: string
  /** The preferred designation's text. */
  term: string
  designations: Designation[]
  definition: string | null
  context_example: string | null
  source: string | null
  /** Null below the editorial roles. */
  notes: string | null
  status: TermStatus
  origin: Origin
  assignee_id: string | null
  created_by_id: string
  created_at: string
  updated_at: string
  version: number
}

export interface Domain {
  id: string
  name: string
}

export interface Concept {
  id: string
  lifecycle: Lifecycle
  superseded_by_id: string | null
  domains: Domain[]
  /** Derived from the entries: the least advanced language wins. */
  status: TermStatus | null
  term_entries: TermEntry[]
  created_by_id: string
  created_at: string
  updated_at: string
  version: number
}

export interface LanguageCell {
  term: string
  status: TermStatus
}

export interface ConceptListItem {
  id: string
  lifecycle: Lifecycle
  status: TermStatus | null
  domains: Domain[]
  languages: Record<string, LanguageCell>
  updated_at: string
}

export interface ConceptPage {
  items: ConceptListItem[]
  total: number
  limit: number
  offset: number
}

export interface ReviewComment {
  id: string
  term_entry_id: string
  author_id: string
  author_name: string
  body: string
  transition: 'submitted' | 'changes_requested' | 'approved' | 'rejected' | null
  created_at: string
}

export interface ChangeHistoryEntry {
  id: string
  field: string
  old_value: string | null
  new_value: string | null
  changed_by_id: string
  changed_by_name: string
  changed_at: string
}

/** An existing designation resembling what is being typed. → D12 */
export interface SimilarDesignation {
  term_entry_id: string
  concept_id: string
  language_code: string
  term: string
  matched: string
  usage_status: UsageStatus
  status: TermStatus
}

export type QueueScope = 'open' | 'mine' | 'all'

/** A configured content language, in term-list column order. → D14 */
export interface WorkspaceLanguage {
  code: string
  name: string
  position: number
}

export interface Workspace {
  name: string
  languages: WorkspaceLanguage[]
}

/** A passage the approved terminology rules out. → D21 */
export interface Finding {
  /** Counted in characters, not UTF-16 units; see `toSegments`. */
  start: number
  end: number
  text: string
  reason: 'forbidden' | 'deprecated' | 'retired'
  designation: string
  usage_note: string | null
  replacement: string | null
  concept_id: string
  /** The same wording is correct in another concept. */
  allowed_elsewhere: boolean
}

/** CSV import. → D11 */
export type ImportTargetStatus = 'draft' | 'proposed' | 'approved'

export interface ImportOptions {
  content: string
  /** One field per column, null to ignore it; null as a whole to go by the
   *  headers. */
  mapping: (string | null)[] | null
  default_language: string | null
  target_status: ImportTargetStatus
  skip_duplicates: boolean
  skip_invalid: boolean
}

export type ImportProblem =
  | 'unreadable'
  | 'empty'
  | 'no_term_column'
  | 'no_language'
  | 'target_twice'

export type ImportErrorCode =
  | 'unknown_language'
  | 'missing_language'
  | 'missing_term'
  | 'missing_preferred'
  | 'several_preferred'
  | 'duplicate_designation'
  | 'invalid_value'
  | 'conflicting_value'
  | 'too_long'

export interface ImportResult {
  imported: boolean
  problem: ImportProblem | null
  columns: { header: string; target: string | null; samples: string[] }[]
  concepts: number
  entries: number
  /** Queued for review instead of approved, for lack of a definition. */
  held_back: number
  new_domains: string[]
  errors: { row: number; code: ImportErrorCode; value: string; column: string | null }[]
  error_count: number
  duplicates: { row: number; language_code: string; term: string; concept_id: string | null }[]
  duplicate_count: number
}

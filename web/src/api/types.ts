export type Role = 'AGENT' | 'L2' | 'L1' | 'EXEC' | 'SETUP'

export type Me = {
  user: { id: string; name: string }
  role: Role
  rank: number | null
  permissions: string[]
  user_roles: { manage: Role[]; edit: Role[] }
  scope: { kind: string; name?: string }
  lender: {
    id: string
    name: string
    demo_mode: boolean
    simulated_now: string | null
    is_synthetic: boolean
  } | null
}

export type OrgTree = {
  regions: { id: string; name: string; branches: { id: string; name: string }[] }[]
}

export type User = {
  id: string
  role: Role
  org_unit_id: string | null
  org_unit_name: string | null
  name: string
  email: string | null
  phone: string | null
  state: 'ACTIVE' | 'DEACTIVATED'
  created_by: string | null
  last_sign_in_at: string | null
  initial_password?: string
}

export type AuditEvent = {
  seq: number
  real_time: string
  simulated_time: string | null
  actor_id: string
  actor_name: string | null
  actor_role: string
  action: string
  entity: string
  entity_id: string
  result: 'OK' | 'BLOCKED' | 'FLAGGED' | 'REJECTED'
  rule_ids: string[] | null
  reason: string | null
  payload: Record<string, unknown>
  hash: string
}

export type Verify = {
  ok: boolean
  checked: number
  first_broken_seq: number | null
}

export type ImportResult = {
  id: string
  state: string
  created_count: number
  updated_count: number
  unchanged_count: number
  closed_count: number
  rejected: { row: number; error: string }[]
}

export type CaseStatus = 'OPEN' | 'IN_PROGRESS' | 'PTP' | 'DISPUTED' | 'PAID' | 'CLOSED'
export type CaseTrack = 'UNROUTED' | 'DIGITAL' | 'FIELD'
export type ScoreBand = 'HIGH' | 'MEDIUM' | 'LOW'
export type AssetTag = 'STANDARD' | 'SMA_0' | 'SMA_1' | 'SMA_2' | 'NPA'
export type ScoreLanguage = 'en' | 'hi' | 'mr'

export type CaseSummary = {
  id: string
  version: number
  status: CaseStatus
  track: CaseTrack
  borrower: {
    name: string | null
    pincode: string
    state: string
  }
  loan_account_last4: string
  portfolio_code: string
  branch_id: string | null
  branch_name: string | null
  dpd: number
  asset_tag: AssetTag
  default_flag: boolean
  overdue_amount: number
  pending_amount: number
  score: {
    value: number
    band: ScoreBand
    source: 'RULES' | 'AI'
    first_reason: string | null
  } | null
  agent: { id: string; name: string } | null
  visitable_from: string | null
  open_promise_due: string | null
  sentiment_band: string | null
  is_synthetic: boolean
}

export type CaseReason = {
  code: string
  params: Record<string, unknown>
  text: string
}

export type CaseTimelineItem = {
  kind: string
  id: string
  at: string
  actor: string
  summary: string
  rule_ids: string[] | null
  flags: string[] | null
  seq?: number
}

export type CaseDetail = {
  id: string
  version: number
  status: CaseStatus
  close_reason: string | null
  track: CaseTrack
  track_since: string
  track_pinned_until: string | null
  track_pin_reason: string | null
  track_pin_text: string | null
  track_pinned_by: string | null
  dpd: number
  asset_tag: AssetTag
  default_flag: boolean
  overdue_amount: number
  pending_amount: number
  overdue_principal: number
  overdue_interest: number
  penal_charges: number
  penal_reason: string | null
  emi_amount: number
  outstanding_total: number | null
  oldest_unpaid_due_date: string
  missed_emis: number | null
  bounce_count: number | null
  as_of_date: string
  loan_account_last4: string
  portfolio: {
    id: string
    code: string
    name: string
    product: string
  }
  branch: { id: string; name: string } | null
  borrower: {
    id: string
    name: string | null
    phone: string | null
    email: string | null
    address: string | null
    pincode: string
    city: string | null
    state: string
    preferred_language: ScoreLanguage
    loan_account_no: string | null
  }
  preferred_language: ScoreLanguage
  score: {
    id: string
    value: number
    band: ScoreBand
    source: 'RULES' | 'AI'
    model_version_id: string
    model_version: number
    trigger: string
    computed_at: string
    reasons: CaseReason[]
  } | null
  allocation: { id: string; agent_id: string; agent_name: string } | null
  open_promise: {
    id: string
    amount: number
    due_date: string
    deadline_at: string
    state: string
    borrower_words: string | null
  } | null
  open_disputes: {
    id: string
    type: string
    note: string | null
    level: string
    state: string
    due_at: string
    created_at: string
  }[]
  open_escalations: {
    id: string
    cause: string
    level: string
    next_action: string
    due_at: string
    state: string
    created_at: string
  }[]
  state_warning: {
    rule_id: string
    state: string
    message: string
  } | null
  opened_at: string | null
  paid_at: string | null
  closed_at: string | null
  reopened_at: string | null
  is_synthetic: boolean
  timeline: CaseTimelineItem[]
}

export type UnmaskField = 'PHONE' | 'EMAIL' | 'LOAN_ACCOUNT_NO'

export type CaseSseEvent = {
  event_id: string
  type: string
  schema_version: number
  case_id: string
  case_version: number | null
  actor_role: string
  real_time: string
  simulated_time: string | null
  audit_seq: number | null
  payload: Record<string, unknown>
}

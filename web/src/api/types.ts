import type { PaymentLink } from './payments'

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

export type OrgPortfolio = {
  id: string
  code: string
  name: string
  product: string
}

export type OrgTree = {
  regions: { id: string; name: string; branches: { id: string; name: string }[] }[]
  portfolios?: OrgPortfolio[]
}

export type OverrideReasonCode = 'HARDSHIP' | 'RELATIONSHIP' | 'WRONG_SCORE' | 'OTHER'

export type PortfolioRuleKind =
  | 'TRACK_THRESHOLD'
  | 'CONTACT_WINDOW'
  | 'CONTACT_CAPS'
  | 'MFI_MEETING_GATE'

export type PortfolioRule = {
  id: string
  portfolio_id: string
  kind: PortfolioRuleKind
  version: number
  params: Record<string, unknown>
  rule_ids: string[]
  active: boolean
  created_by: string | null
  created_by_name: string | null
  created_at: string
}

export type DefaultRuleCondition = {
  on: boolean
  value: number | null
}

export type DefaultRuleParams = {
  missed_emis_gte: DefaultRuleCondition
  dpd_gt: DefaultRuleCondition
  overdue_amount_gte: DefaultRuleCondition
}

export type DefaultRulePreviewResult = {
  preview_id: string
  would_set: number
  would_clear: number
  would_move_to_field: number
}

export type DefaultRule = {
  id: string
  portfolio_id: string
  version: number
  params: DefaultRuleParams
  preview: {
    would_set: number
    would_clear: number
    would_move_to_field: number
  }
  changed?: number
  rule_ids: string[]
  active: boolean
  created_by: string | null
  created_by_name: string | null
  created_at: string
}

export type ScorecardSummary = {
  model_version_id: string
  version: number
  source: 'RULES' | 'AI'
  v2_active: boolean
  v2_version: number | null
  params: {
    dpd_tiers: { min: number; max: number | null; points: number }[]
    bounce_per_item: number
    bounce_max: number
    missed_per_item: number
    missed_max: number
    broken_ptp_per_item: number
    broken_ptp_max: number
    kept_ptp_deduction: number
    no_answer_14d_points: number
  }
  rule_ids: string[]
}

export type PortfolioRulesBundle = {
  portfolio: OrgPortfolio
  rules: PortfolioRule[]
  default_rule: DefaultRule
  scorecard: ScorecardSummary
  holdout: HoldoutCounts
}

/** R14-BR3, BR6: the hold-out as a mechanism with its counts; no lift figure. */
export type HoldoutCounts = {
  cases: number
  open: number
  total: number
  share: number | null
  outcomes_simulated: boolean
}

type BandRates = Record<'HIGH' | 'MEDIUM' | 'LOW', { n: number; bad_rate: number | null }>

/** O19 proposal (R14-BR4, BR5). */
export type LearningProposal = {
  id: string
  portfolio_id: string
  kind: 'SCORECARD' | 'TRACK_THRESHOLD' | 'V2_MODEL'
  version: number
  origin: 'LEARNING_JOB' | 'HAND_DRAFT'
  state: 'PROPOSED' | 'APPROVED' | 'ACTIVE' | 'REJECTED' | 'EXPIRED' | 'RETIRED'
  current_params: Record<string, unknown> | null
  proposed_params: Record<string, unknown>
  change_sentences: string[]
  validation: {
    n: number
    current: {
      auc: number | null
      bands?: BandRates
      field_share?: number | null
      good_above?: number | null
    }
    proposed: {
      auc: number | null
      bands?: BandRates
      field_share?: number | null
      good_above?: number | null
    }
  } | null
  labelled_cases: number | null
  impact: { open_cases: number; band_changes: number; track_changes: number } | null
  fairness: {
    limit_points: number
    flagged: boolean
    states: {
      state: string
      n: number
      high_share_current: number
      high_share_proposed: number
      moved_points: number
      flagged: boolean
    }[]
  } | null
  needs_second_approver: boolean
  drafted_by: string | null
  drafted_by_name: string | null
  decided_by: string | null
  decided_by_name: string | null
  decision_reason: string | null
  expires_at: string
  created_at: string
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
  recording_id?: string | null
  retain_until?: string | null
  call_duration_s?: number | null
  recording_state?: string | null
  // NOTE items (R20-BR7, R20-BR8). `text` is the typed note or the latest transcript; null for the Executive.
  note_kind?: 'TEXT' | 'VOICE'
  language?: string
  captured_at?: string
  gps_time?: string | null
  uploaded_at?: string | null
  transcript_status?: string | null
  text?: string | null
  transcript_version?: number | null
  transcript_edited?: boolean
  premade?: boolean
  has_audio?: boolean
}

export type TranscriptVersion = {
  version: number
  text: string | null
  source: 'AI' | 'AGENT'
  model_name: string | null
  model_version: string | null
  edited_by: string | null
  created_at: string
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
  excess_amount: number // paid above the overdue amount (R21-BR5)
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
    // R19-BR4: the person's band and reasons (last 90 days, newest first); absent for the Executive (R19-BR5).
    sentiment_band?: 'NEGATIVE' | 'NEUTRAL' | 'POSITIVE' | null
    sentiment_signals?: { reason: string; value: -1 | 0 | 1; label_by: 'AI' | 'RULES'; occurred_at: string }[]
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
  allocation: {
    id: string
    agent_id: string
    agent_name: string
    assigned_at?: string | null
    notice_channel?: string | null
    notice_sent_at?: string | null
    posted_on?: string | null
    visitable_from?: string | null
  } | null
  open_promise: {
    id: string
    amount: number
    due_date: string
    deadline_at: string
    state: string
    borrower_words: string | null
  } | null
  payment_link: PaymentLink | null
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

import { buildQuery, call } from './client'
import type { FairScoreWeightsConfig } from './setup'

export type LeaderboardPeriod = 'CURRENT' | 'LAST_MONTH'

export type LeaderboardRow = {
  agent_id: string
  agent_name: string
  branch_id: string
  branch_name: string
  region_id: string | null
  region_name: string | null
  fair_score: number
  counted_cases: number
  total_allocated_cases: number
  ranked: boolean
  rank: number | null
  rank_label: string
  violation_count: number
  dispute_count: number
  confirmed_amount_paise: number
  promise_kept_rate: number | null
  promise_kept: number
  promise_total: number
  verified_visits: number
  contacts_per_case: number
}

export type LeaderboardManagerResponse = {
  period: LeaderboardPeriod
  from_date: string
  to_date: string
  weights_version: number
  weights: FairScoreWeightsConfig
  min_cases_for_rank: number
  total_ranked: number
  is_synthetic: boolean
  demo_mode: boolean
  view: 'MANAGER'
  rows: LeaderboardRow[]
}

export type LeaderboardAgentResponse = {
  period: LeaderboardPeriod
  from_date: string
  to_date: string
  weights_version: number
  weights: FairScoreWeightsConfig
  min_cases_for_rank: number
  total_ranked: number
  is_synthetic: boolean
  demo_mode: boolean
  view: 'AGENT'
  me: Omit<LeaderboardRow, 'agent_name'> & { total_ranked: number }
  score_spread: { score: number; ranked: boolean; is_me: boolean }[]
  weekly_trend: {
    label: string
    as_of_date: string
    fair_score: number
    confirmed_amount_paise: number
    counted_cases: number
  }[]
}

export type LeaderboardResponse = LeaderboardManagerResponse | LeaderboardAgentResponse

export type AgentEvidencePayment = {
  id: string
  case_id: string
  loan_account_last4: string
  source: 'WEBHOOK' | 'POLL' | 'CASH'
  amount_paise: number
  applied_paise: number
  confirmed_at: string
  bank_ref: string | null
  gateway_payment_id: string | null
  audit_seq: number | null
  audit_hash: string | null
}

export type AgentEvidencePenalty = {
  kind: 'FLAGGED_VIOLATION' | 'AGENT_CONDUCT_DISPUTE'
  entity: string
  entity_id: string
  case_id: string
  loan_account_last4: string
  rule_ids: string[]
  points: number
  occurred_at: string
  audit_seq: number | null
  audit_hash: string | null
}

export type AgentEvidenceEventsResponse = {
  agent: {
    id: string
    branch_id: string | null
    branch_name: string | null
    name?: string
  }
  period: LeaderboardPeriod
  from_date: string
  to_date: string
  weights_version: number
  payments: AgentEvidencePayment[]
  penalties: AgentEvidencePenalty[]
}

export const getLeaderboard = (params: {
  period?: LeaderboardPeriod
  branch_id?: string
  region_id?: string
  weights_version?: string
} = {}) =>
  call<LeaderboardResponse>(
    `/leaderboard${buildQuery(params)}`,
    {},
    'Could not load the agent leaderboard.',
  )

export const getAgentLeaderboardEvents = (
  agentId: string,
  params: { period?: LeaderboardPeriod; weights_version?: string } = {},
) =>
  call<AgentEvidenceEventsResponse>(
    `/leaderboard/agents/${agentId}/events${buildQuery(params)}`,
    {},
    'Could not load score evidence events.',
  )

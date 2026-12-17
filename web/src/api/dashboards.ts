import { buildQuery, call } from './client'
import { subscribeSse } from './sse'
import type { AssetTag, Role } from './types'
import type { LeaderboardRow } from './leaderboard'

export type DashboardDrilldown = {
  operation: 'O3' | 'O24'
  path: string
  web_route: string
  params: Record<string, string>
}

export type DashboardAgeingBucket = {
  bucket: AssetTag
  label: string
  count: number
  overdue_amount: number
  drilldown: DashboardDrilldown
}

export type DashboardBreakdownBranch = {
  branch_id: string
  branch_name: string
  region_id: string | null
  region_name: string | null
  open_cases: number
  open_overdue_paise: number
  confirmed_collected_paise: number
  collection_rate: number
  resolution_rate: number
  drilldown: DashboardDrilldown
}

export type DashboardBreakdownRegion = {
  region_id: string
  region_name: string
  open_cases: number
  open_overdue_paise: number
  confirmed_collected_paise: number
  collection_rate: number
  resolution_rate: number
  drilldown: DashboardDrilldown
}

export type DashboardBreakdownPortfolio = {
  portfolio_id: string
  portfolio_code: string
  portfolio_name: string
  product: string
  open_cases: number
  open_overdue_paise: number
  confirmed_collected_paise: number
  collection_rate: number
  resolution_rate: number
  drilldown: DashboardDrilldown
}

export type CostPerRecovery = {
  per_100_recovered_inr: number | null
  total_cost_inr: number
  recovered_paise: number
  unit_costs_label: string
  breakdown: {
    sms_count: number
    email_count: number
    whatsapp_count: number
    call_count: number
    call_minutes: number
    visit_count: number
  }
  drilldown: DashboardDrilldown
}

export type DashboardLivePin = {
  visit_id: string
  case_id: string
  branch_id: string | null
  branch_name: string | null
  agent_id: string
  agent_name: string
  lat: number
  lng: number
  at: string
  loan_account_last4: string
  borrower_masked: string | null
  pincode: string
  flags: string[]
  review_state: string
  verified: boolean
}

export type DashboardBranchCount = {
  branch_id: string
  branch_name: string
  region_id: string | null
  region_name: string | null
  visits_today: number
  agents_active_today: number
  lat: number | null
  lng: number | null
}

export type DashboardLastCheckin = {
  agent_id: string
  agent_name: string
  branch_id: string | null
  branch_name: string | null
  last_checkin_at: string
  visits_today: number
}

export type DashboardSummary = {
  as_of: string
  period: { from: string; to: string }
  role: Role
  is_synthetic: boolean
  demo_mode: boolean
  collection_rate: {
    rate: number
    collected_paise: number
    due_paise: number
    drilldown: DashboardDrilldown
  }
  resolution_rate: {
    rate: number
    resolved_count: number
    open_count: number
    drilldown: DashboardDrilldown
  }
  ageing: DashboardAgeingBucket[]
  roll_rate: {
    rate: number
    rolled_count: number
    total_count: number
    drilldown: DashboardDrilldown
  }
  cost_per_recovery: CostPerRecovery | null
  missing: 'UNIT_COSTS' | null
  by_branch: DashboardBreakdownBranch[]
  by_region: DashboardBreakdownRegion[]
  by_portfolio: DashboardBreakdownPortfolio[]
  portfolios: { id: string; code: string; name: string }[]
  agent_performance: {
    weights_version: number
    total_ranked: number
    rows: LeaderboardRow[]
  }
  today: {
    date: string
    mode: 'PINS' | 'BRANCH_COUNTS'
    visits_count: number
    calls_count: number
    payments_count: number
    payments_amount_paise: number
    last_checkins: DashboardLastCheckin[]
    pins: DashboardLivePin[]
    branch_counts: DashboardBranchCount[]
    drilldown: {
      visits: DashboardDrilldown
      calls: DashboardDrilldown
      payments: DashboardDrilldown
    }
  }
}

export type DashboardLiveEvent = {
  event_id: string
  type: 'visit.recorded' | 'payment.confirmed' | 'call.completed'
  at: string
  branch_id: string | null
  branch_name: string | null
  pin?: DashboardLivePin | null
  count_delta?: number
  agent_id?: string
  agent_name?: string
  payment_id?: string
  amount_paise?: number
  case_id?: string
  contact_attempt_id?: string
  call_duration_s?: number | null
}

export type DashboardFilters = {
  from?: string
  to?: string
  org_unit_id?: string
  portfolio_id?: string
}

export const getDashboardSummary = (filters: DashboardFilters = {}) =>
  call<DashboardSummary>(
    `/dashboards/summary${buildQuery(filters)}`,
    {},
    'Could not load the dashboard summary.',
  )

export function subscribeDashboardLive(
  filters: { org_unit_id?: string },
  onEvent: (event: DashboardLiveEvent) => void,
  onStatus?: (connected: boolean) => void,
): () => void {
  return subscribeSse<DashboardLiveEvent>(`/dashboards/live${buildQuery(filters)}`, onEvent, onStatus)
}

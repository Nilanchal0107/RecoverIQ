import { call } from './client'

// Allocation board W05 (O11, O60–O64, O12, O13; R04).
export type Filter = 'BRANCH' | 'BUCKET_SKILL' | 'CERTIFICATE' | 'CAPACITY'
export type NoticeChannel = 'SMS' | 'EMAIL' | 'POST'

type CaseRef = {
  case_id: string
  case_version: number
  borrower_name: string | null
  loan_account_last4: string
  asset_tag: string
}
export type Proposal = CaseRef & {
  allocation_id: string
  agent_id: string
  agent_name: string
  rank_score: number
  eligibility: Record<Filter, boolean>
}
export type Attention = CaseRef & {
  reason: 'NO_ELIGIBLE_AGENT' | 'NO_ACTIVITY_7_DAYS' | 'CAPACITY_LOWERED' | 'AGENT_ENDED'
  failed_filter?: Filter
  end_reason?: string
  agent_name?: string
}
export type RunResult = { run_id: string; proposed: Proposal[]; needs_attention: Attention[] }
export type ConfirmResult = {
  confirmed: { id: string; case_id: string; notice_channel: NoticeChannel; visitable_from: string | null }[]
  failed: { allocation_id: string; code: string; message: string }[]
}
export type AgentLoad = {
  id: string
  name: string
  open_cases: number
  capacity: number
  skills: string[]
  cert_valid_until: string | null
  grace_ends: string | null
  eligible: boolean
  performance: number
}

const post = (body: object) => ({ method: 'POST', body: JSON.stringify(body) })

export const runAllocation = (branchId: string) =>
  call<RunResult>('/allocations/run', post({ branch_id: branchId }), 'Could not run the allocation.')

export const confirmAllocations = (items: { allocation_id: string; case_version: number; notice_channel: NoticeChannel }[]) =>
  call<ConfirmResult>('/allocations/confirm', post({ items }), 'Could not confirm the allocations.')

export const discardAllocations = (ids: string[]) =>
  call<{ discarded: string[] }>('/allocations/discard', post({ allocation_ids: ids }), 'Could not discard the proposals.')

export const reassignCase = (body: {
  case_id: string
  version: number
  agent_id: string
  reason: string
  notice_channel: NoticeChannel
}) => call<{ id: string }>('/allocations/reassign', post(body), 'Could not reassign the case.')

export const setPostedOn = (allocationId: string, postedOn: string) =>
  call<{ visitable_from: string }>(`/allocations/${allocationId}/posted-on`, post({ posted_on: postedOn }), 'Could not save the posting date.')

export const listNeedsAttention = (branchId: string) =>
  call<Attention[]>(`/allocations/needs-attention?branch_id=${branchId}`, {}, 'Could not load the cases that need attention.')

export const listAgents = (branchId: string) =>
  call<AgentLoad[]>(`/agents?branch_id=${branchId}`, {}, 'Could not load the agents.')

export const setCapacity = (agentId: string, capacity: number) =>
  call<AgentLoad>(`/agents/${agentId}`, { method: 'PATCH', body: JSON.stringify({ capacity }) }, 'Could not save the capacity.')

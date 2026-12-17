import { call, download, send } from './client'
import type { ChannelSwitches } from './messages'

// Lender and branch setup: pin codes (O65, W06), agencies (O85–O88, W17) and settings (O93, O18, W19).
export type PincodeResult = { added: number; removed: number; rejected: { row: number; error: string }[] }

export function putPincodes(branchId: string, file: File): Promise<PincodeResult> {
  const form = new FormData()
  form.append('file', file)
  return call(`/org-units/${branchId}/pincodes`, { method: 'PUT', body: form }, 'Could not load the pin codes.')
}

export type AgencyType = 'CORPORATE' | 'INDIVIDUAL'
export type AgencyFields = {
  name: string
  type: AgencyType
  correspondence_address: string
  engagement_start: string
  engagement_end: string | null
  purpose: string
}
export type Agency = AgencyFields & { id: string; changed_at: string; reminder_due: boolean }

export const listAgencies = () => call<Agency[]>('/agencies', {}, 'Could not load the agencies.')

export const createAgency = (body: AgencyFields) =>
  call<Agency>('/agencies', { method: 'POST', body: JSON.stringify(body) }, 'Could not save the agency.')

export const changeAgency = (id: string, body: Partial<AgencyFields>) =>
  call<Agency>(`/agencies/${id}`, { method: 'PATCH', body: JSON.stringify(body) }, 'Could not save the agency.')

export async function agenciesCsv(): Promise<Blob> {
  const res = await send('/agencies/export.csv', {})
  if (!res.ok) throw new Error('Could not export the agency list.')
  return res.blob()
}

export const UNIT_COST_KEYS = ['sms', 'email', 'whatsapp', 'call_per_minute', 'visit'] as const
export const DISPUTE_TYPES = ['PAID_CLAIM', 'AMOUNT_WRONG', 'NOT_MY_LOAN', 'AGENT_CONDUCT', 'OTHER'] as const
export const FAIR_SCORE_BUCKETS = ['STANDARD', 'SMA_0', 'SMA_1', 'SMA_2', 'NPA'] as const
// The shortest periods in months (R16-BR2). The server refuses a shorter one.
export const RETENTION_KEYS = ['recording_months', 'voice_note_months', 'borrower_months'] as const
export const SHORTEST_MONTHS = { recording_months: 6, voice_note_months: 6, borrower_months: 12 } as const
export type FairScoreWeightsConfig = {
  weights: Record<(typeof FAIR_SCORE_BUCKETS)[number], number>
  penalties: { flagged_violation: number; agent_conduct_dispute: number }
}
export type Settings = {
  unit_costs?: { version: number; value: Record<(typeof UNIT_COST_KEYS)[number], number> }
  dispute_owners: { version: number; value: Record<(typeof DISPUTE_TYPES)[number], 'L1' | 'L2'> }
  channel_switches: { version: number; value: ChannelSwitches }
  far_visit_km: { version: number; value: { km: number } }
  cash_limit: { version: number; value: { inr: number } }
  fair_score_weights: { version: number; value: FairScoreWeightsConfig }
  retention_overrides: { version: number; value: Record<(typeof RETENTION_KEYS)[number], number> }
}

export const getSettings = () => call<Settings>('/settings', {}, 'Could not load the settings.')

export const putSetting = (
  key: 'unit_costs' | 'dispute_owners' | 'far_visit_km' | 'cash_limit' | 'fair_score_weights' | 'retention_overrides',
  value: object,
) => call<{ version: number }>(`/settings/${key}`, { method: 'PUT', body: JSON.stringify({ value }) }, 'Could not save the setting.')

export const downloadDueDiligencePack = () =>
  download('/exports/due-diligence', 'due-diligence-pack.pdf', 'Could not export the due-diligence pack.')

import { buildQuery, call } from './client'

// Compliance rules (O104, O18, W10), the manual reminder (O6, W04) and the demo inbox (O91, W18).
export type Channel = 'SMS' | 'EMAIL' | 'WHATSAPP'
export type ChannelSwitches = { sms: boolean; email: boolean; whatsapp: boolean }
export type Product = 'PL' | 'TW' | 'MFI' | 'CC' | 'OTHER'

export const createPortfolio = (body: { code: string; name: string; product: Product }) =>
  call<{ id: string }>('/portfolios', { method: 'POST', body: JSON.stringify(body) }, 'Could not add the portfolio.')

export const saveChannelSwitches = (value: ChannelSwitches) =>
  call<{ version: number; warnings: string[] }>(
    '/settings/channel_switches',
    { method: 'PUT', body: JSON.stringify({ value }) },
    'Could not save the channels.',
  )

export const sendNudge = (caseId: string, templateKey: 'REMINDER') =>
  call<{ status: string; channel: Channel }>(
    `/cases/${caseId}/nudges`,
    { method: 'POST', body: JSON.stringify({ template_key: templateKey }) },
    'Could not send the reminder.',
  )

export type InboxMessage = {
  id: string
  case_id: string
  channel: Channel
  template_key: string
  language: string
  status: 'SIMULATED' | 'FAILED'
  at: string
  text: string
  borrower: { name: string | null; phone: string | null; email: string | null }
}

// R17-BR6: an agent OTP that was not sent (demo mode, phone not on the allow-list). Only on the first page.
export type DemoOtp = { id: string; phone: string; agent: string; otp: string; at: string; expires_at: string }

export const listDemoInbox = (cursor?: string) =>
  call<{ items: InboxMessage[]; next_cursor: string | null; otps: DemoOtp[] }>(
    `/demo/inbox${buildQuery({ cursor })}`,
    {},
    'Could not load the demo inbox.',
  )

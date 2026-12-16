import { call } from './client'

// Payment links (O7, W04) and the pending payments (O66, W08).
export type PaymentLink = {
  id: string
  amount: number // paise
  short_url: string
  purpose: 'QR' | 'MANAGER' | 'NUDGE'
  status: 'CREATED' | 'PAID' | 'EXPIRED' | 'CANCELLED'
  expire_by: string
}

export const createPaymentLink = (caseId: string, amount: number) =>
  call<PaymentLink & { label: string }>(
    `/cases/${caseId}/payment-links`,
    { method: 'POST', body: JSON.stringify({ amount, purpose: 'MANAGER' }) },
    'Could not create the payment link.',
  )

type PendingPayment = {
  id: string
  case_id: string
  borrower_name: string | null
  amount: number
  agent_name: string | null
  since: string
}

export type PendingPayments = {
  links_unpaid: (PendingPayment & { purpose: PaymentLink['purpose']; expire_by: string })[]
  cash_awaiting_deposit: (PendingPayment & { deposit_due_at: string | null; overdue: boolean })[]
  unmatched_webhook_events: {
    id: string
    case_id: string
    event_type: string
    gateway_link_id: string | null
    gateway_payment_id: string | null
    since: string
  }[]
}

/** The Executive gets totals only (R10-BR6). */
export type PendingTotals = {
  totals: {
    links_unpaid: { count: number; amount: number }
    cash_awaiting_deposit: { count: number; amount: number }
    unmatched_webhook_events: { count: number }
  }
}

export const getPendingPayments = () =>
  call<PendingPayments | PendingTotals>('/payments/pending', {}, 'Could not load the pending payments.')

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
  paid_too_much: (PendingPayment & { excess_amount: number; source: 'WEBHOOK' | 'POLL' | 'CASH' })[]
}

/** The Executive gets totals only (R10-BR6). */
export type PendingTotals = {
  totals: {
    links_unpaid: { count: number; amount: number }
    cash_awaiting_deposit: { count: number; amount: number }
    unmatched_webhook_events: { count: number }
    paid_too_much: { count: number; amount: number }
  }
}

export const getPendingPayments = () =>
  call<PendingPayments | PendingTotals>('/payments/pending', {}, 'Could not load the pending payments.')

// O32, O67: the L2 manager of the branch decides on the deposit of a cash payment. Each decision is final (R10-BR5).
export const confirmDeposit = (paymentId: string, bankRef: string) =>
  call(
    `/payments/${paymentId}/deposit-confirmation`,
    { method: 'POST', body: JSON.stringify({ bank_ref: bankRef }) },
    'Could not confirm the deposit.',
  )

export const rejectDeposit = (paymentId: string, reason: string) =>
  call(
    `/payments/${paymentId}/deposit-rejection`,
    { method: 'POST', body: JSON.stringify({ reason }) },
    'Could not reject the deposit.',
  )

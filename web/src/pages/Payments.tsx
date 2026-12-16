import { useCallback, useEffect, useState } from 'react'
import { Link, useOutletContext } from 'react-router-dom'
import { AlertTriangle, Banknote, Hourglass, Link2 } from 'lucide-react'
import {
  confirmDeposit,
  getPendingPayments,
  rejectDeposit,
  type Me,
  type PendingPayments,
  type PendingTotals,
} from '../api'
import { FormModal } from '../components/cases/FollowUpModals'
import { formatErrorMessage, formatInrFromPaise, formatIstDateTime } from '../lib/format'

// W08 Pending payments (R10-BR6). The server gives each role its own view, and the Executive gets totals only.
// The L2 manager confirms or rejects the deposit of cash here (R10-BR5).
export default function Payments() {
  const me = useOutletContext<Me | undefined>()
  const [data, setData] = useState<PendingPayments | PendingTotals>()
  const [error, setError] = useState('')

  const load = useCallback(() => {
    getPendingPayments()
      .then((next) => {
        setData(next)
        setError('')
      })
      .catch((err) => setError(formatErrorMessage(err)))
  }, [])
  useEffect(load, [load])

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Pending payments</h1>
          <p>Payments that are not confirmed. A case becomes Paid only after the gateway or the bank confirms the money.</p>
        </div>
      </div>
      {error && (
        <div className="callout bad" role="alert">
          <div>{error}</div>
        </div>
      )}
      {!data && !error && <div className="card card-body muted">Loading…</div>}
      {data && ('totals' in data ? <Totals totals={data.totals} /> : <Lists data={data} canDecide={!!me?.permissions.includes('O32')} onChange={load} />)}
    </div>
  )
}

function Totals({ totals }: PendingTotals) {
  const { links_unpaid: links, cash_awaiting_deposit: cash, unmatched_webhook_events: unmatched, paid_too_much: excess } = totals
  return (
    <div className="card card-body">
      <dl className="kv">
        <dt>Links not paid</dt>
        <dd className="num">
          {links.count} · {formatInrFromPaise(links.amount)}
        </dd>
        <dt>Cash without a confirmed deposit</dt>
        <dd className="num">
          {cash.count} · {formatInrFromPaise(cash.amount)}
        </dd>
        <dt>Gateway events without a link</dt>
        <dd className="num">{unmatched.count}</dd>
        <dt>Paid too much, for a refund</dt>
        <dd className="num">
          {excess.count} · {formatInrFromPaise(excess.amount)}
        </dd>
      </dl>
    </div>
  )
}

type Cash = PendingPayments['cash_awaiting_deposit'][number]

function Lists({ data, canDecide, onChange }: { data: PendingPayments; canDecide: boolean; onChange: () => void }) {
  const { links_unpaid: links, cash_awaiting_deposit: cash, unmatched_webhook_events: unmatched, paid_too_much: excess } = data
  const [decision, setDecision] = useState<{ kind: 'confirm' | 'reject'; cash: Cash }>()
  return (
    <>
      <div className="card">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Case</th>
                <th>Amount</th>
                <th>Mode</th>
                <th>Agent</th>
                <th>Since</th>
                <th>State</th>
                {canDecide && <th>Deposit</th>}
              </tr>
            </thead>
            <tbody>
              {cash.map((x) => (
                <tr key={x.id}>
                  <td>
                    <Link to={`/cases/${x.case_id}`}>{x.borrower_name}</Link>
                  </td>
                  <td className="num">{formatInrFromPaise(x.amount)}</td>
                  <td>
                    <span className="badge b-warn">
                      <Banknote size={12} />
                      Cash
                    </span>
                  </td>
                  <td>{x.agent_name ?? '—'}</td>
                  <td>{formatIstDateTime(x.since)}</td>
                  <td>
                    {x.overdue ? (
                      <span className="badge b-bad">
                        <AlertTriangle size={12} />
                        Deposit overdue
                      </span>
                    ) : (
                      'Awaiting deposit'
                    )}
                    {x.deposit_due_at && <div className="cell-sub">Due {formatIstDateTime(x.deposit_due_at)}</div>}
                  </td>
                  {canDecide && (
                    <td>
                      <div className="btn-row">
                        <button className="btn primary" onClick={() => setDecision({ kind: 'confirm', cash: x })}>
                          Confirm
                        </button>
                        <button className="btn" onClick={() => setDecision({ kind: 'reject', cash: x })}>
                          Reject
                        </button>
                      </div>
                    </td>
                  )}
                </tr>
              ))}
              {links.map((x) => (
                <tr key={x.id}>
                  <td>
                    <Link to={`/cases/${x.case_id}`}>{x.borrower_name}</Link>
                  </td>
                  <td className="num">{formatInrFromPaise(x.amount)}</td>
                  <td>
                    <span className="badge b-info">
                      <Link2 size={12} />
                      {x.purpose === 'QR' ? 'QR' : 'Link'}
                    </span>
                  </td>
                  <td>{x.agent_name ?? '—'}</td>
                  <td>{formatIstDateTime(x.since)}</td>
                  <td>
                    <Hourglass size={12} /> Awaiting gateway
                    <div className="cell-sub">Valid until {formatIstDateTime(x.expire_by)}</div>
                  </td>
                  {canDecide && <td />}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!links.length && !cash.length && <p className="card-body muted">No pending payments.</p>}
      </div>

      {decision && (
        <DepositModal {...decision} key={decision.cash.id} onDone={onChange} onClose={() => setDecision(undefined)} />
      )}

      {excess.length > 0 && (
        <div className="card" style={{ marginTop: 16 }}>
          <div className="card-head">
            <h3>Paid too much: refund in the lender&apos;s books</h3>
            <span className="sub">The borrower paid more than the overdue amount. RecoverIQ does not make refunds.</span>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Case</th>
                  <th>Paid</th>
                  <th>Too much</th>
                  <th>Mode</th>
                  <th>Confirmed</th>
                </tr>
              </thead>
              <tbody>
                {excess.map((x) => (
                  <tr key={x.id}>
                    <td>
                      <Link to={`/cases/${x.case_id}`}>{x.borrower_name}</Link>
                    </td>
                    <td className="num">{formatInrFromPaise(x.amount)}</td>
                    <td className="num">
                      <b>{formatInrFromPaise(x.excess_amount)}</b>
                    </td>
                    <td>{x.source === 'CASH' ? 'Cash' : 'Online'}</td>
                    <td>{formatIstDateTime(x.since)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {unmatched.length > 0 && (
        <div className="card" style={{ marginTop: 16 }}>
          <div className="card-head">
            <h3>Gateway events without a link</h3>
            <span className="sub">The poller tries them again every 5 minutes</span>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Case</th>
                  <th>Event</th>
                  <th>Gateway link</th>
                  <th>Gateway payment</th>
                  <th>Since</th>
                </tr>
              </thead>
              <tbody>
                {unmatched.map((x) => (
                  <tr key={x.id}>
                    <td>
                      <Link to={`/cases/${x.case_id}`}>Open case</Link>
                    </td>
                    <td className="mono">{x.event_type}</td>
                    <td className="mono">{x.gateway_link_id ?? '—'}</td>
                    <td className="mono">{x.gateway_payment_id ?? '—'}</td>
                    <td>{formatIstDateTime(x.since)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </>
  )
}

/** O32 or O67. The server refuses a second decision, so the text says that it is final. */
function DepositModal({
  kind,
  cash,
  onDone,
  onClose,
}: {
  kind: 'confirm' | 'reject'
  cash: Cash
  onDone: () => void
  onClose: () => void
}) {
  const [text, setText] = useState('')
  const confirm = kind === 'confirm'
  return (
    <FormModal
      title={confirm ? 'Confirm the deposit' : 'Reject the deposit'}
      action={confirm ? 'Confirm deposit' : 'Reject deposit'}
      disabled={!text.trim()}
      onSubmit={() => (confirm ? confirmDeposit(cash.id, text) : rejectDeposit(cash.id, text))}
      onDone={onDone}
      onClose={onClose}
    >
      <p>
        {cash.borrower_name} · <b className="num">{formatInrFromPaise(cash.amount)}</b> · {cash.agent_name ?? 'No agent'}
      </p>
      <p className="muted">
        {confirm
          ? 'Confirm only if the bank received this full amount. The borrower then gets the FINAL receipt. You cannot change this.'
          : 'Reject if the bank received a different amount. The reminders start again, and the regional manager gets an escalation. You cannot change this.'}
      </p>
      <label>
        {confirm ? 'Bank reference' : 'Reason'}
        <input value={text} onChange={(e) => setText(e.target.value)} maxLength={confirm ? 100 : 500} required autoFocus />
      </label>
    </FormModal>
  )
}

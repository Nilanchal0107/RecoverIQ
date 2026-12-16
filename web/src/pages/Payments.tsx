import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertTriangle, Banknote, Hourglass, Link2 } from 'lucide-react'
import { getPendingPayments, type PendingPayments, type PendingTotals } from '../api'
import { formatErrorMessage, formatInrFromPaise, formatIstDateTime } from '../lib/format'

// W08 Pending payments (R10-BR6). The server gives each role its own view, and the Executive gets totals only.
// The [Confirm] and [Reject] buttons for cash come with TK-19.
export default function Payments() {
  const [data, setData] = useState<PendingPayments | PendingTotals>()
  const [error, setError] = useState('')

  useEffect(() => {
    getPendingPayments()
      .then(setData)
      .catch((err) => setError(formatErrorMessage(err)))
  }, [])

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
      {data && ('totals' in data ? <Totals totals={data.totals} /> : <Lists data={data} />)}
    </div>
  )
}

function Totals({ totals }: PendingTotals) {
  const { links_unpaid: links, cash_awaiting_deposit: cash, unmatched_webhook_events: unmatched } = totals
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
      </dl>
    </div>
  )
}

function Lists({ data }: { data: PendingPayments }) {
  const { links_unpaid: links, cash_awaiting_deposit: cash, unmatched_webhook_events: unmatched } = data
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
                  </td>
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
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!links.length && !cash.length && <p className="card-body muted">No pending payments.</p>}
      </div>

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

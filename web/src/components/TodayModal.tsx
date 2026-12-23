import { Link } from 'react-router-dom'
import { X } from 'lucide-react'
import type { DashboardLivePin } from '../api'
import { demoCalls, demoPayments } from '../data/demo'
import { formatInrFromPaise, formatIstDateTime } from '../lib/format'

export type TodayKind = 'visits' | 'calls' | 'payments'

/** Demo mode only: today's sample visits, calls or payments behind the "View" buttons of W02. */
export default function TodayModal({
  kind,
  asOf,
  pins,
  logRoute,
  onClose,
}: {
  kind: TodayKind
  asOf: string
  pins: DashboardLivePin[]
  logRoute: string
  onClose: () => void
}) {
  const rows =
    kind === 'visits'
      ? pins.map((p) => ({
          at: p.at,
          agent: p.agent_name,
          borrower: p.borrower_masked ?? 'Borrower',
          last4: p.loan_account_last4,
          detail: `${p.branch_name ?? ''} · ${p.pincode}`,
          result: 'GPS verified',
        }))
      : kind === 'calls'
        ? demoCalls(asOf).map((c) => ({
            ...c,
            detail: `${Math.floor(c.seconds / 60)}m ${c.seconds % 60}s`,
            result: c.outcome,
          }))
        : demoPayments(asOf).map((p) => ({ ...p, detail: p.source, result: formatInrFromPaise(p.paise) }))

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label={`Today's ${kind}`} onClick={onClose}>
      <div
        className="card modal"
        style={{ width: 'min(820px, 95vw)', maxHeight: '85vh', overflow: 'auto', padding: 18 }}
        onClick={(e) => e.stopPropagation()}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h3>
            Today&apos;s {kind} <span className="demo-tag">Synthetic data</span>
          </h3>
          <button type="button" className="btn sm" onClick={onClose} autoFocus>
            <X size={14} />
            Close
          </button>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Time (IST)</th>
                <th>Agent</th>
                <th>Borrower</th>
                <th>{kind === 'visits' ? 'Branch · pin code' : kind === 'calls' ? 'Duration' : 'Paid by'}</th>
                <th>{kind === 'visits' ? 'Check-in' : kind === 'calls' ? 'Outcome' : 'Confirmed'}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={`${r.at}-${r.last4}`}>
                  <td className="num">{formatIstDateTime(r.at)}</td>
                  <td className="cell-main">{r.agent}</td>
                  <td>
                    <div>{r.borrower}</div>
                    <div className="cell-sub mono">••••{r.last4}</div>
                  </td>
                  <td className="muted">{r.detail}</td>
                  <td>
                    <span className="badge b-ok num">{r.result}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Link to={logRoute} className="muted" style={{ textDecoration: 'underline', fontSize: 12.5 }}>
          Open the audit log
        </Link>
      </div>
    </div>
  )
}

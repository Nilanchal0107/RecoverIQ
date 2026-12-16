import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listEscalations, type EscalationItem } from '../api'
import { formatErrorMessage, formatInrFromPaise, formatIstDateTime } from '../lib/format'

const CAUSE_LABEL: Record<string, string> = {
  LATE_VIOLATION: 'Offline rule violation (LATE_VIOLATION)',
  FLAGGED_VISIT: 'Flagged visit (MOCK_LOCATION)',
  PTP_BROKEN_REPEAT: 'Repeated broken promises',
  TASK_OVERDUE: 'Task overdue',
  DEPOSIT_OVERDUE: 'Cash deposit overdue',
  DEPOSIT_REJECTED: 'Cash deposit rejected',
  CURE_HELD: 'Cure held',
}

// W07 Escalations inbox (O14; R15-AC2, R17-BR3): shows branch/region escalations ordered by open state & newest.
export default function Escalations() {
  const [stateFilter, setStateFilter] = useState<'ALL' | 'OPEN' | 'ACTIONED' | 'CLOSED'>('OPEN')
  const [items, setItems] = useState<EscalationItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const res = await listEscalations({
        ...(stateFilter !== 'ALL' ? { state: stateFilter } : {}),
        limit: '50',
      })
      setItems(res.items)
    } catch (err) {
      setError(formatErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [stateFilter])

  useEffect(() => {
    void load()
  }, [load])

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Escalations</h1>
          <div className="sub">Branch and region escalations requiring manager follow-up (W07)</div>
        </div>
      </div>

      {error && (
        <div className="callout bad" role="alert">
          {error}
        </div>
      )}

      <div className="card">
        <div className="toolbar">
          <div className="seg" role="group" aria-label="Escalation state filter">
            {(['OPEN', 'ACTIONED', 'CLOSED', 'ALL'] as const).map((s) => (
              <button
                key={s}
                type="button"
                className={stateFilter === s ? 'on' : ''}
                onClick={() => setStateFilter(s)}
              >
                {s === 'ALL' ? 'All' : s}
              </button>
            ))}
          </div>
          <button type="button" className="btn sm" onClick={() => void load()} disabled={loading}>
            Refresh
          </button>
        </div>

        <div className="card-body">
          {loading ? (
            <p className="muted">Loading escalations…</p>
          ) : items.length === 0 ? (
            <p className="muted" style={{ margin: 0 }}>
              No escalations match this filter.
            </p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Cause</th>
                    <th>Case / Borrower</th>
                    <th>Portfolio</th>
                    <th>Level</th>
                    <th>Next action</th>
                    <th>Owner</th>
                    <th>Due / Raised (IST)</th>
                    <th>State</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((esc) => (
                    <tr key={esc.id}>
                      <td>
                        <span className={esc.cause === 'LATE_VIOLATION' || esc.cause === 'FLAGGED_VISIT' ? 'badge b-bad' : 'badge b-warn'}>
                          {esc.cause}
                        </span>
                        <div className="cell-sub">{CAUSE_LABEL[esc.cause] ?? esc.cause}</div>
                      </td>
                      <td>
                        <Link to={`/cases/${esc.case_id}`} style={{ fontWeight: 600 }}>
                          {esc.borrower.name ?? 'Borrower'} · {esc.borrower.loan_account_no ?? ''}
                        </Link>
                        <div className="cell-sub">
                          DPD {esc.dpd} · {formatInrFromPaise(esc.overdue_amount)}
                        </div>
                      </td>
                      <td>{esc.portfolio_name}</td>
                      <td>{esc.level}</td>
                      <td>{esc.next_action}</td>
                      <td>{esc.owner_name ?? esc.level}</td>
                      <td className="mono">
                        <div>Due {formatIstDateTime(esc.due_at, 'short')}</div>
                        <div className="cell-sub">Raised {formatIstDateTime(esc.created_at, 'short')}</div>
                      </td>
                      <td>
                        <span className={esc.state === 'OPEN' ? 'badge b-bad' : esc.state === 'ACTIONED' ? 'badge b-warn' : 'badge b-ok'}>
                          {esc.state}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

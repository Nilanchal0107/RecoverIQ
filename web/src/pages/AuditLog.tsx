import { Fragment, useCallback, useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Download, ShieldAlert, ShieldCheck } from 'lucide-react'
import { downloadAuditCsv, listAuditEvents, verifyChain, type AuditEvent, type Verify } from '../api'
import { formatErrorMessage, formatIstDateTime, istDayBoundary } from '../lib/format'

// W14 Audit log (R15-BR1 – BR3). The server sends only the events in the reader's scope, and payloads hold
// IDs and masked values only (R15-BR2). "Verify chain" checks the lender's whole chain (O25).
const ACTIONS = [
  'LOGIN',
  'LOGIN_FAILED',
  'LOGOUT',
  'USER_CREATED',
  'USER_UPDATED',
  'USER_DEACTIVATED',
  'FIRST_EXEC_CREATED',
  'AUDIT_EXPORTED',
  'PAYMENT_CONFIRMED',
  'CASH_RECORDED',
  'VISIT_RECORDED',
  'CALL_COMPLETED',
  'NUDGE_SENT',
  'CASE_STATUS_CHANGED',
  'CASE_AGED',
  'DISPUTE_RESOLVED',
  'SETTING_CHANGED',
  'GUARD_DECISION',
]
const RESULT_BADGE: Record<AuditEvent['result'], string> = {
  OK: 'b-ok',
  REJECTED: 'b-warn',
  BLOCKED: 'b-bad',
  FLAGGED: 'b-warn',
}

function readFiltersFromParams(sp: URLSearchParams): Record<string, string | undefined> {
  const keys = ['entity', 'entity_id', 'actor_id', 'action', 'result', 'from', 'to']
  const out: Record<string, string | undefined> = {}
  for (const k of keys) {
    const val = sp.get(k)
    if (val) out[k] = val
  }
  return out
}

export default function AuditLog() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [filters, setFilters] = useState<Record<string, string | undefined>>(() => readFiltersFromParams(searchParams))

  useEffect(() => {
    setFilters(readFiltersFromParams(searchParams))
  }, [searchParams])
  const [items, setItems] = useState<AuditEvent[]>([])
  const [cursor, setCursor] = useState<string | null>(null)
  const [open, setOpen] = useState<number | null>(null)
  const [check, setCheck] = useState<Verify | 'running' | null>(null)
  const [error, setError] = useState('')

  const load = useCallback(
    async (more: string | null) => {
      setError('')
      try {
        const page = await listAuditEvents({ ...filters, cursor: more ?? undefined })
        setItems((now) => (more ? [...now, ...page.items] : page.items))
        setCursor(page.next_cursor)
      } catch (err) {
        setError(formatErrorMessage(err, 'Could not load the audit log.'))
      }
    },
    [filters],
  )

  useEffect(() => {
    load(null)
  }, [load])

  const actors = useMemo(() => {
    const map = new Map<string, string>()
    items.forEach((item) => map.set(item.actor_id, `${item.actor_name ?? item.actor_id.slice(0, 8)} · ${item.actor_role}`))
    return [...map.entries()]
  }, [items])

  const setFilter = (key: string, value: string) =>
    setFilters((prev) => ({ ...prev, [key]: value || undefined }))
  const broken = check && check !== 'running' && !check.ok ? check.first_broken_seq : null

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Audit log</h1>
          <p>Each action is one event in a hash chain. A changed or missing event breaks the chain at that event.</p>
        </div>
        <div className="btn-row">
          <button
            className="btn"
            onClick={() =>
              downloadAuditCsv(filters)
                .then(() => load(null))
                .catch((err) => setError(formatErrorMessage(err)))
            }
          >
            <Download size={15} />
            Export CSV
          </button>
          <button
            className="btn primary"
            disabled={check === 'running'}
            onClick={async () => {
              setCheck('running')
              try {
                setCheck(await verifyChain())
              } catch (err) {
                setCheck(null)
                setError(formatErrorMessage(err, 'The check failed.'))
              }
            }}
          >
            <ShieldCheck size={15} />
            {check === 'running' ? 'Checking…' : 'Verify chain'}
          </button>
        </div>
      </div>

      {check &&
        check !== 'running' &&
        (check.ok ? (
          <div className="callout ok" role="status">
            <ShieldCheck size={17} />
            <div>Chain verified to seq {check.checked}.</div>
          </div>
        ) : (
          <div className="callout bad" role="alert">
            <ShieldAlert size={17} />
            <div>
              The chain is broken at seq {check.first_broken_seq}. The events before it are correct (
              {check.checked} checked).
            </div>
          </div>
        ))}
      {error && (
        <div className="callout bad" role="alert">
          <div>{error}</div>
        </div>
      )}

      <div className="card">
        <div className="toolbar">
          <select className="select" aria-label="Actor" onChange={(e) => setFilter('actor_id', e.target.value)}>
            <option value="">All actors</option>
            {actors.map(([id, label]) => (
              <option key={id} value={id}>
                {label}
              </option>
            ))}
          </select>
          <select
            className="select"
            aria-label="Action"
            value={filters.action ?? ''}
            onChange={(e) => setFilter('action', e.target.value)}
          >
            <option value="">All actions</option>
            {ACTIONS.map((action) => (
              <option key={action}>{action}</option>
            ))}
          </select>
          <input
            className="select"
            aria-label="Case or record ID"
            placeholder="Case or record ID"
            value={filters.entity_id ?? ''}
            onChange={(e) => setFilter('entity_id', e.target.value.trim())}
          />
          <label className="muted">
            From{' '}
            <input
              className="select"
              type="date"
              onChange={(e) => setFilter('from', istDayBoundary(e.target.value, false))}
            />
          </label>
          <label className="muted">
            To{' '}
            <input
              className="select"
              type="date"
              onChange={(e) => setFilter('to', istDayBoundary(e.target.value, true))}
            />
          </label>
          {(filters.from || filters.to || filters.action || filters.entity_id) && (
            <button
              type="button"
              className="btn sm"
              onClick={() => {
                setFilters({})
                setSearchParams(new URLSearchParams())
              }}
            >
              Clear filters
            </button>
          )}
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th className="r">Seq</th>
                <th>Time (IST)</th>
                <th>Actor</th>
                <th>Action</th>
                <th>Record</th>
                <th>Result</th>
                <th>Hash</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <Fragment key={item.seq}>
                  <tr
                    className={item.seq === broken ? 'row-bad' : undefined}
                    onClick={() => setOpen(open === item.seq ? null : item.seq)}
                    style={{ cursor: 'pointer' }}
                  >
                    <td className="r num">{item.seq}</td>
                    <td>
                      <div>{formatIstDateTime(item.real_time, 'medium')}</div>
                      {item.simulated_time && (
                        <div className="cell-sub">Simulated {formatIstDateTime(item.simulated_time, 'medium')}</div>
                      )}
                    </td>
                    <td>
                      <div className="cell-main">{item.actor_name ?? item.actor_id.slice(0, 8)}</div>
                      <div className="cell-sub">{item.actor_role}</div>
                    </td>
                    <td className="mono">{item.action}</td>
                    <td>
                      <div>{item.entity}</div>
                      <div className="cell-sub mono">{item.entity_id.slice(0, 8)}</div>
                    </td>
                    <td>
                      <span className={`badge ${RESULT_BADGE[item.result]}`}>{item.result}</span>
                    </td>
                    <td className="mono" title={item.hash}>
                      {item.hash.slice(0, 12)}…
                    </td>
                  </tr>
                  {open === item.seq && (
                    <tr>
                      <td colSpan={7}>
                        <pre className="mono payload">{JSON.stringify(item.payload, null, 2)}</pre>
                      </td>
                    </tr>
                  )}
                </Fragment>
              ))}
              {!items.length && (
                <tr>
                  <td colSpan={7} className="muted">
                    No events match these filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
        {cursor && (
          <div className="card-body">
            <button className="btn sm" onClick={() => load(cursor)}>
              Show older events
            </button>
          </div>
        )}
      </div>

      <p className="footnote">
        Click a row to see its payload. Payloads hold IDs and masked values only. Demo data is synthetic.
      </p>
    </div>
  )
}

import { Fragment, useCallback, useEffect, useMemo, useState } from 'react'
import { Download, ShieldCheck, ShieldAlert } from 'lucide-react'
import { downloadAuditCsv, listAuditEvents, verifyChain, type AuditEvent, type Verify } from '../api'

// W14 Audit log (R15-BR1 – BR3). The server sends only the events in the reader's scope, and payloads hold
// IDs and masked values only (R15-BR2). "Verify chain" checks the lender's whole chain (O25).
const ACTIONS = ['LOGIN', 'LOGIN_FAILED', 'LOGOUT', 'USER_CREATED', 'USER_UPDATED', 'USER_DEACTIVATED', 'FIRST_EXEC_CREATED', 'AUDIT_EXPORTED']
const RESULT_BADGE: Record<AuditEvent['result'], string> = { OK: 'b-ok', REJECTED: 'b-warn', BLOCKED: 'b-bad', FLAGGED: 'b-warn' }

const time = (iso: string) => new Date(iso).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'medium', timeZone: 'Asia/Kolkata' })

export default function AuditLog() {
  const [filters, setFilters] = useState<Record<string, string | undefined>>({})
  const [items, setItems] = useState<AuditEvent[]>([])
  const [cursor, setCursor] = useState<string | null>(null)
  const [open, setOpen] = useState<number | null>(null)
  const [check, setCheck] = useState<Verify | 'running' | null>(null)
  const [error, setError] = useState('')

  const load = useCallback(async (more: string | null) => {
    setError('')
    try {
      const page = await listAuditEvents({ ...filters, cursor: more ?? undefined })
      setItems((now) => (more ? [...now, ...page.items] : page.items))
      setCursor(page.next_cursor)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not load the audit log.')
    }
  }, [filters])
  useEffect(() => { load(null) }, [load])

  const actors = useMemo(() => {
    const m = new Map<string, string>()
    items.forEach((e) => m.set(e.actor_id, `${e.actor_name ?? e.actor_id.slice(0, 8)} · ${e.actor_role}`))
    return [...m.entries()]
  }, [items])

  const set = (key: string, value: string) => setFilters((f) => ({ ...f, [key]: value || undefined }))
  const day = (value: string, end: boolean) => (value ? `${value}T${end ? '23:59:59' : '00:00:00'}+05:30` : '')
  const broken = check && check !== 'running' && !check.ok ? check.first_broken_seq : null

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Audit log</h1>
          <p>Each action is one event in a hash chain. A changed or missing event breaks the chain at that event.</p>
        </div>
        <div className="btn-row">
          <button className="btn" onClick={() => downloadAuditCsv(filters).then(() => load(null)).catch((e) => setError(e.message))}>
            <Download size={15} />Export CSV
          </button>
          <button className="btn primary" disabled={check === 'running'} onClick={async () => {
            setCheck('running')
            try { setCheck(await verifyChain()) } catch (e) { setCheck(null); setError(e instanceof Error ? e.message : 'The check failed.') }
          }}>
            <ShieldCheck size={15} />{check === 'running' ? 'Checking…' : 'Verify chain'}
          </button>
        </div>
      </div>

      {check && check !== 'running' && (check.ok
        ? <div className="callout ok" role="status"><ShieldCheck size={17} /><div>Chain verified to seq {check.checked}.</div></div>
        : <div className="callout bad" role="alert"><ShieldAlert size={17} /><div>The chain is broken at seq {check.first_broken_seq}. The events before it are correct ({check.checked} checked).</div></div>)}
      {error && <div className="callout bad" role="alert"><div>{error}</div></div>}

      <div className="card">
        <div className="toolbar">
          <select className="select" aria-label="Actor" onChange={(e) => set('actor_id', e.target.value)}>
            <option value="">All actors</option>
            {actors.map(([id, label]) => <option key={id} value={id}>{label}</option>)}
          </select>
          <select className="select" aria-label="Action" onChange={(e) => set('action', e.target.value)}>
            <option value="">All actions</option>
            {ACTIONS.map((a) => <option key={a}>{a}</option>)}
          </select>
          <input className="select" aria-label="Case or record ID" placeholder="Case or record ID" onChange={(e) => set('entity_id', e.target.value.trim())} />
          <label className="muted">From <input className="select" type="date" onChange={(e) => set('from', day(e.target.value, false))} /></label>
          <label className="muted">To <input className="select" type="date" onChange={(e) => set('to', day(e.target.value, true))} /></label>
        </div>
        <div className="table-wrap">
          <table>
            <thead><tr><th className="r">Seq</th><th>Time (IST)</th><th>Actor</th><th>Action</th><th>Record</th><th>Result</th><th>Hash</th></tr></thead>
            <tbody>
              {items.map((e) => (
                <Fragment key={e.seq}>
                  <tr className={e.seq === broken ? 'row-bad' : undefined} onClick={() => setOpen(open === e.seq ? null : e.seq)} style={{ cursor: 'pointer' }}>
                    <td className="r num">{e.seq}</td>
                    <td><div>{time(e.real_time)}</div>{e.simulated_time && <div className="cell-sub">Simulated {time(e.simulated_time)}</div>}</td>
                    <td><div className="cell-main">{e.actor_name ?? e.actor_id.slice(0, 8)}</div><div className="cell-sub">{e.actor_role}</div></td>
                    <td className="mono">{e.action}</td>
                    <td><div>{e.entity}</div><div className="cell-sub mono">{e.entity_id.slice(0, 8)}</div></td>
                    <td><span className={`badge ${RESULT_BADGE[e.result]}`}>{e.result}</span></td>
                    <td className="mono" title={e.hash}>{e.hash.slice(0, 12)}…</td>
                  </tr>
                  {open === e.seq && (
                    <tr><td colSpan={7}><pre className="mono payload">{JSON.stringify(e.payload, null, 2)}</pre></td></tr>
                  )}
                </Fragment>
              ))}
              {!items.length && <tr><td colSpan={7} className="muted">No events match these filters.</td></tr>}
            </tbody>
          </table>
        </div>
        {cursor && <div className="card-body"><button className="btn sm" onClick={() => load(cursor)}>Show older events</button></div>}
      </div>
      <p className="footnote">Click a row to see its payload. Payloads hold IDs and masked values only. Demo data is synthetic.</p>
    </div>
  )
}

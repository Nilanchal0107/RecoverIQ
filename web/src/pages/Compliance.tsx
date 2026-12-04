import { CheckCircle2, FileDown, Link as LinkIcon, ShieldCheck } from 'lucide-react'
import { BLOCKED_EVENTS, RULES } from '../data/mock'

const CHAIN = [
  { seq: 48213, at: '10:40:12', ev: 'case.score_updated', actor: 'system', hash: '9f2c…e41a' },
  { seq: 48212, at: '10:39:58', ev: 'nudge.blocked CR-01', actor: 'nudge-engine', hash: '3b77…0c9d' },
  { seq: 48211, at: '10:38:40', ev: 'payment.confirmed', actor: 'gateway-webhook', hash: 'a10e…7f32' },
  { seq: 48210, at: '10:36:05', ev: 'visit.checked_in', actor: 'AG-117', hash: '61d4…b8e0' },
  { seq: 48209, at: '10:35:51', ev: 'rule.updated CR-01', actor: 'neha.k (L2)', hash: 'e5a9…2d17' },
]

export default function Compliance() {
  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Compliance</h1>
          <p>Rules from the RBI recovery directions, in force from 1 January 2027. Checked before every call, message, visit and allocation.</p>
        </div>
        <div className="btn-row"><button className="btn"><FileDown size={15} />Audit export</button></div>
      </div>

      <div className="grid g-kpi" style={{ gridTemplateColumns: 'repeat(4, minmax(0,1fr))' }}>
        <div className="card kpi"><div className="label">Actions checked (7 days)</div><div className="value num">18,406</div><div className="delta muted">calls, messages, visits, allocations</div></div>
        <div className="card kpi"><div className="label">Blocked</div><div className="value num">111</div><div className="delta muted">0.6% of attempts</div></div>
        <div className="card kpi"><div className="label">Flagged after sync</div><div className="value num">3</div><div className="delta muted">offline actions re-checked</div></div>
        <div className="card kpi"><div className="label">Audit chain</div><div className="value" style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 18 }}><ShieldCheck size={20} color="var(--ok)" />Intact</div><div className="delta muted">verified 10:40 today</div></div>
      </div>

      <div className="card" style={{ marginTop: 16 }}>
        <div className="card-head"><h3>Active rules</h3><span className="sub">Edits are versioned and logged</span></div>
        <div className="table-wrap" style={{ marginTop: 10 }}>
          <table>
            <thead><tr><th>ID</th><th>Rule</th><th>Applies to</th><th>Source</th><th className="r">Blocked (7d)</th><th>Status</th></tr></thead>
            <tbody>
              {RULES.map((r) => (
                <tr key={r.id}>
                  <td className="mono">{r.id}</td>
                  <td><div className="cell-main">{r.name}</div><div className="cell-sub">{r.detail}</div></td>
                  <td>{r.scope}</td>
                  <td className="muted">{r.ref}</td>
                  <td className="r num">{r.blocked}</td>
                  <td><span className="badge b-ok"><CheckCircle2 size={12} />Enforced</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid g-1-1" style={{ marginTop: 16 }}>
        <div className="card">
          <div className="card-head"><h3>Recently blocked</h3><span className="sub">Today</span></div>
          <div className="card-body" style={{ paddingTop: 6 }}>
            <div className="rows">
              {BLOCKED_EVENTS.map((b, i) => (
                <div key={i}>
                  <span className="mono muted" style={{ width: 42 }}>{b.time}</span>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div className="cell-main">{b.action}</div>
                    <div className="cell-sub">{b.who} · {b.note}</div>
                  </div>
                  <span className="badge b-bad">{b.rule}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
        <div className="card">
          <div className="card-head"><h3>Audit log</h3><span className="sub">Append-only, hash-chained</span></div>
          <div className="table-wrap" style={{ marginTop: 10 }}>
            <table>
              <thead><tr><th>Seq</th><th>Time</th><th>Event</th><th>Actor</th><th>Hash</th></tr></thead>
              <tbody>
                {CHAIN.map((r) => (
                  <tr key={r.seq}>
                    <td className="mono muted">{r.seq}</td>
                    <td className="mono">{r.at}</td>
                    <td className="mono">{r.ev}</td>
                    <td>{r.actor}</td>
                    <td className="mono muted"><span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}><LinkIcon size={11} />{r.hash}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  )
}

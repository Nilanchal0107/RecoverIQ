import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { CheckCircle2, CircleSlash, FileDown, Link2, MessageSquareText, Phone, ShieldAlert, ShieldCheck } from 'lucide-react'
import { CASES, inr } from '../data/mock'
import { BucketBadge, StatusBadge } from '../components/ui'

export default function CaseDetail() {
  const { id } = useParams()
  const c = CASES.find((x) => x.id === id) ?? CASES[0]
  const [sent, setSent] = useState(2)
  const [blocked, setBlocked] = useState(false)
  const who = c.agent ?? 'Nudge engine'
  const amt = '₹' + c.emi.toLocaleString('en-IN')
  const events: { k: string; t: string; title: string; note: string }[] = []
  if (c.status === 'Paid') events.push({ k: 'ok', t: 'Today, 10:38 · Gateway webhook', title: `Payment confirmed: ${amt}`, note: 'Signature verified, posted once. Receipt sent by SMS. Pending reminders cancelled.' })
  events.push({ k: 'brand', t: 'Today, 09:12 · System', title: `Score recomputed: ${c.score}`, note: 'Triggered by the overnight repayment file.' })
  if (c.channel === 'Field') events.push({ k: 'ok', t: `4 Dec, 16:48 · ${who}`, title: 'Visit logged, GPS verified', note: `Check-in 120 m from registered address (accuracy ±14 m). Voice note in ${c.lang}, transcribed.` })
  else events.push({ k: '', t: '4 Dec, 12:20 · Nudge engine', title: 'Payment link opened', note: 'Opened on mobile; no payment yet.' })
  if (c.status === 'PTP') events.push({ k: '', t: `3 Dec, 13:30 · ${c.agent ?? 'Tele-calling'}`, title: `Promise to pay: ${amt} by 12 Dec`, note: 'Borrower cited delayed salary. Call recorded with consent.' })
  events.push({ k: '', t: '2 Dec, 11:05 · Nudge engine', title: 'SMS reminder with payment link', note: `Sent in ${c.lang}. Grievance officer details included.` })
  if (c.status === 'Broken PTP') events.push({ k: 'bad', t: '28 Nov · System', title: 'Promise to pay broken', note: `${amt} promised for 28 Nov; no confirmed payment. Escalated to L2 queue.` })
  if (c.status === 'Dispute') events.push({ k: 'bad', t: '27 Nov · Borrower', title: 'Dispute raised', note: 'Borrower says EMI was paid by NEFT on 5 Nov. Routed to dispute desk; contact paused.' })
  if (c.channel === 'Field') events.push({ k: '', t: '19 Nov, 10:02 · System', title: 'Pre-visit notice sent', note: 'Agency name and agent ID sent by SMS, one day before the first visit.' })
  events.push({ k: '', t: '18 Nov, 06:00 · Import', title: 'Case opened', note: `Created from the lender file. ${c.bucket}, ${c.dpd - 17} days past due at intake.` })
  const remind = () => (sent < 3 ? setSent(sent + 1) : setBlocked(true))

  return (
    <div className="page">
      <div className="crumb"><Link to="/queue">Case queue</Link> / {c.id}</div>
      <div className="page-head">
        <div>
          <h1 style={{ display: 'flex', alignItems: 'center', gap: 10 }}>{c.borrower} <StatusBadge s={c.status} /></h1>
          <p className="mono">{c.loanNo} · {c.product} · {c.city} {c.pin}</p>
        </div>
        <div className="btn-row">
          <button className="btn"><Phone size={15} />Call via bridge</button>
          <button className="btn" onClick={remind}><MessageSquareText size={15} />Send reminder</button>
          <button className="btn primary"><FileDown size={15} />Evidence pack</button>
        </div>
      </div>

      {sent === 3 && !blocked && (
        <div className="callout" style={{ marginBottom: 16, background: 'var(--ok-soft)', borderColor: '#cfe5d6', color: '#245c3c' }}>
          <CheckCircle2 size={17} style={{ flex: 'none' }} />
          <div><b>Reminder sent</b> by SMS in {c.lang}, with payment link and grievance officer details. 3 of 3 reminders used this week.</div>
        </div>
      )}
      {blocked && (
        <div className="callout bad" style={{ marginBottom: 16 }}>
          <ShieldAlert size={17} style={{ flex: 'none' }} />
          <div><b>Blocked by Compliance Guard.</b> Frequency cap reached: 3 of 3 reminders sent to this borrower in the last 7 days (CR-06, RBI para 100Z). Next allowed: 8 Dec, 08:00. This attempt is recorded in the audit log.</div>
        </div>
      )}

      <div className="grid g-2-1">
        <div className="stack">
          <div className="card">
            <div className="card-head"><h3>Risk score</h3><span className="sub">Scorecard v1 · updated 09:12 today</span></div>
            <div className="card-body" style={{ display: 'flex', gap: 28, alignItems: 'flex-start' }}>
              <div>
                <div style={{ fontSize: 34, fontWeight: 600, letterSpacing: '-0.02em' }} className="num">{c.score}</div>
                <div className="score-bar" style={{ width: 96, height: 6 }}><i style={{ width: `${c.score}%`, background: c.score >= 70 ? 'var(--bad)' : c.score >= 55 ? 'var(--accent)' : c.score >= 35 ? 'var(--warn)' : 'var(--ok)' }} /></div>
                <div style={{ marginTop: 12 }}><span className={`badge ${c.channel === 'Field' ? 'b-brand' : 'b-info'}`}>Routed to {c.channel}</span></div>
              </div>
              <div style={{ flex: 1 }}>
                <div className="muted" style={{ fontSize: 12.5, marginBottom: 6 }}>Why this score</div>
                <ol style={{ margin: 0, paddingLeft: 18, display: 'flex', flexDirection: 'column', gap: 6 }}>
                  {c.reasons.map((r) => <li key={r}>{r}</li>)}
                </ol>
                <div className="cell-sub" style={{ marginTop: 10 }}>Location is not used as a scoring input.</div>
              </div>
            </div>
          </div>

          <div className="card">
            <div className="card-head"><h3>Activity</h3><span className="sub">Every action, in order</span></div>
            <div className="card-body">
              <div className="tl">
                {events.map((e, i) => (
                  <div key={i} className={`tl-item ${e.k}`}><div className="tl-time">{e.t}</div><div className="tl-title">{e.title}</div><div className="tl-note">{e.note}</div></div>
                ))}
              </div>
            </div>
          </div>
        </div>

        <div className="stack">
          <div className="card">
            <div className="card-head"><h3>Loan</h3><BucketBadge b={c.bucket} /></div>
            <div className="card-body">
              <dl className="kv">
                <dt>Overdue</dt><dd className="num"><b>{inr(c.overdue)}</b></dd>
                <dt>EMI</dt><dd className="num">{inr(c.emi)}</dd>
                <dt>Days past due</dt><dd className="num">{c.dpd}</dd>
                <dt>Bounced EMIs</dt><dd className="num">{c.bounces}</dd>
                <dt>Phone</dt><dd className="mono">{c.phoneMasked}</dd>
                <dt>Language</dt><dd>{c.lang}</dd>
                <dt>Agent</dt><dd>{c.agent ?? '—'}</dd>
              </dl>
            </div>
          </div>

          <div className="card">
            <div className="card-head"><h3>Payment</h3><span className="sub">Gateway confirmed only</span></div>
            <div className="card-body">
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13 }}>
                <Link2 size={15} className="muted" />
                <span className="mono">rzp.io/l/{c.id.toLowerCase()}</span>
                <span className="badge b-neutral" style={{ marginLeft: 'auto' }}>Test mode</span>
              </div>
              <div className="cell-sub" style={{ marginTop: 8 }}>Status changes to Paid only when a signed gateway webhook arrives. An agent cannot mark a case paid.</div>
            </div>
          </div>

          <div className="card">
            <div className="card-head"><h3>Compliance checks</h3><ShieldCheck size={16} color="var(--ok)" /></div>
            <div className="card-body" style={{ paddingTop: 6 }}>
              {[
                { ok: true, t: 'Contact within 08:00–19:00', r: '100Y(4)' },
                { ok: true, t: 'Pre-visit notice sent 19 Nov', r: '100L' },
                { ok: true, t: 'Agent IIBF certified', r: '100I' },
                { ok: true, t: 'Calls recorded, retained to May 2027', r: '100P' },
                { ok: !blocked, t: sent === 3 ? 'Reminder cap reached (3 of 3)' : 'Reminders this week: 2 of 3', r: '100Z' },
              ].map((x) => (
                <div className="check" key={x.t}>
                  {x.ok ? <CheckCircle2 size={16} className="ic" color="var(--ok)" /> : <CircleSlash size={16} className="ic" color="var(--bad)" />}
                  <span>{x.t}</span><span className="ref">RBI {x.r}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

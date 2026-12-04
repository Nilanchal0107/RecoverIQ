import { CloudOff, MapPin, Mic, Wifi } from 'lucide-react'
import { AGENTS, CASES } from '../data/mock'

// Pin positions on a schematic of the Thane–Kalyan–Navi Mumbai belt (not to scale).
const VISITS = [
  { x: 22, y: 30, who: 'Sachin Bhosale', t: '10:21', ok: true },
  { x: 30, y: 44, who: 'Sachin Bhosale', t: '09:48', ok: true },
  { x: 58, y: 26, who: 'Kiran Jadhav', t: '10:05', ok: true },
  { x: 66, y: 38, who: 'Kiran Jadhav', t: '09:31', ok: false },
  { x: 44, y: 66, who: 'Mohsin Shaikh', t: '10:33', ok: true },
  { x: 52, y: 78, who: 'Mohsin Shaikh', t: '09:56', ok: true },
  { x: 36, y: 56, who: 'Sachin Bhosale', t: '08:52', ok: true },
]

export default function Field() {
  const kalyan = CASES.filter((c) => c.channel === 'Field' && c.city === 'Kalyan')
  const today = (kalyan.length >= 4 ? kalyan : [...kalyan, ...CASES.filter((c) => c.channel === 'Field' && c.city !== 'Kalyan').map((c) => ({ ...c, pin: ['421301', '421304', '421306'][c.score % 3] }))]).slice(0, 4)
  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Field activity</h1>
          <p>Today's check-ins with GPS and time stamps. Thane, Kalyan and Navi Mumbai.</p>
        </div>
        <div className="btn-row"><select className="select"><option>Thane region</option><option>Pune region</option></select></div>
      </div>

      <div className="grid" style={{ gridTemplateColumns: '1fr 310px' }}>
        <div className="stack">
          <div className="card">
            <div className="card-head" style={{ paddingBottom: 12 }}><h3>Check-ins today</h3><span className="sub num">7 visits · 1 flagged</span></div>
            <div className="map">
              <svg viewBox="0 0 100 100" preserveAspectRatio="none">
                <path d="M0 62 C 18 58, 26 70, 40 72 S 70 90, 100 84 L100 100 L0 100Z" fill="#dbe6e8" />
                <path d="M8 0 C 14 20, 10 40, 18 60" stroke="#dbe6e8" strokeWidth="3" fill="none" />
                <path d="M0 40 L100 30" stroke="#fff" strokeWidth="1.4" />
                <path d="M30 0 L48 100" stroke="#fff" strokeWidth="1.4" />
                <path d="M60 0 C 62 30, 56 60, 70 100" stroke="#fff" strokeWidth="1" fill="none" />
                <path d="M0 18 L100 12" stroke="#fff" strokeWidth="0.8" />
                <path d="M78 0 L86 100" stroke="#fff" strokeWidth="0.8" />
                <path d="M0 52 L100 58" stroke="#fff" strokeWidth="0.6" />
              </svg>
              <span style={{ position: 'absolute', left: '14%', top: '14%', fontSize: 11, letterSpacing: '0.08em', color: '#9aa39f', fontWeight: 600 }}>THANE</span>
              <span style={{ position: 'absolute', left: '70%', top: '15%', fontSize: 11, letterSpacing: '0.08em', color: '#9aa39f', fontWeight: 600 }}>KALYAN</span>
              <span style={{ position: 'absolute', left: '56%', top: '64%', fontSize: 11, letterSpacing: '0.08em', color: '#9aa39f', fontWeight: 600 }}>NAVI MUMBAI</span>
              {VISITS.map((v, i) => (
                <div className="pin" key={i} style={{ left: `${v.x}%`, top: `${v.y}%` }}>
                  <span style={{ background: v.ok ? 'var(--brand)' : 'var(--bad)' }} />
                  {(i === 0 || i === 2 || i === 3 || i === 4) && <label>{v.who.split(' ')[0]} · {v.t}{v.ok ? '' : ' · 1.8 km off'}</label>}
                </div>
              ))}
              <div className="map-legend">
                <span><span className="dot" style={{ color: 'var(--brand)' }} /> Verified</span>
                <span><span className="dot" style={{ color: 'var(--bad)' }} /> Far from address</span>
              </div>
              <div className="map-credit">Schematic · map tiles © OpenStreetMap in production</div>
            </div>
          </div>

          <div className="card">
            <div className="card-head"><h3>Agents on duty</h3><span className="sub">Sync status from device</span></div>
            <div className="table-wrap" style={{ marginTop: 10 }}>
              <table>
                <thead><tr><th>Agent</th><th>Branch</th><th className="r">Visits</th><th className="r">PTPs</th><th className="r">Collected</th><th>Device</th><th>IIBF</th></tr></thead>
                <tbody>
                  {AGENTS.slice(0, 6).map((a, i) => (
                    <tr key={a.id}>
                      <td><div className="cell-main">{a.name}</div><div className="cell-sub mono">{a.id}</div></td>
                      <td>{a.city}</td>
                      <td className="r num">{[4, 3, 2, 5, 0, 3][i]}</td>
                      <td className="r num">{[2, 1, 1, 2, 0, 1][i]}</td>
                      <td className="r num">{['₹8,400', '₹3,150', '₹0', '₹12,600', '—', '₹4,200'][i]}</td>
                      <td>{i === 1 ? <span className="badge b-warn"><CloudOff size={12} />Offline · 3 queued</span> : i === 4 ? <span className="muted">Not logged in</span> : <span className="badge b-ok"><Wifi size={12} />Synced {['2m', '', '6m', '1m', '', '9m'][i]} ago</span>}</td>
                      <td>{a.iibf ? <span className="badge b-neutral">Certified</span> : <span className="badge b-bad">Missing</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div>
          <div className="muted" style={{ fontSize: 12.5, marginBottom: 8 }}>Agent app · Kiran Jadhav</div>
          <div className="phone">
            <div className="phone-screen">
              <div className="phone-status"><span>10:41</span><span>✈︎</span></div>
              <div className="phone-bar"><div className="t">Today's worklist</div><div className="s">Kalyan · 9 cases · sorted by priority</div></div>
              <div className="offline"><CloudOff size={13} />Offline. Changes are saved on this phone.</div>
              <div className="p-list">
                {today.map((c, i) => (
                  <div className="p-card" key={c.id}>
                    <div className="n"><span>{c.borrower}</span><span className="num">{c.score}</span></div>
                    <div className="muted">{c.reasons[0]}</div>
                    <div style={{ display: 'flex', gap: 6, marginTop: 6, alignItems: 'center' }}>
                      <MapPin size={12} className="muted" /><span className="muted">{c.pin}</span>
                      {i === 0 && <span className="badge b-ok" style={{ marginLeft: 'auto', height: 19, fontSize: 11 }}>Visited 10:05</span>}
                      {i === 1 && <span className="badge b-warn" style={{ marginLeft: 'auto', height: 19, fontSize: 11 }}>Visitable 6 Dec</span>}
                    </div>
                  </div>
                ))}
              </div>
              <div className="p-outbox">
                <div style={{ fontWeight: 600, marginBottom: 4 }}>Waiting to sync · 3</div>
                <div className="muted">Visit check-in · 10:05 (GPS ±11 m)</div>
                <div className="muted" style={{ display: 'flex', alignItems: 'center', gap: 4 }}><Mic size={11} />Voice note, Marathi · 0:42</div>
                <div className="muted">Promise to pay · ₹4,500 on 12 Dec</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

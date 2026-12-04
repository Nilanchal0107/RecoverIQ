import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Download } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { AGEING, CASES, KPIS, STATE_SENTIMENT, TREND, inr } from '../data/mock'
import { BucketBadge, Kpi, Score, StatusBadge } from '../components/ui'

const axis = { fontSize: 12, fill: '#7b807d' }

export default function Overview() {
  const nav = useNavigate()
  const broken = CASES.filter((c) => c.status === 'Broken PTP').slice(0, 5)
  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Portfolio overview</h1>
          <p>All branches · as of 5 Dec 2026, 10:40</p>
        </div>
        <div className="btn-row">
          <select className="select" defaultValue="mtd"><option value="mtd">Month to date</option><option>Last 30 days</option><option>Quarter</option></select>
          <button className="btn"><Download size={15} />Export</button>
        </div>
      </div>

      <div className="grid g-kpi">
        <Kpi label="Overdue accounts" value={KPIS.accounts.toLocaleString('en-IN')} delta="+38 since Monday" />
        <Kpi label="Overdue amount" value={`₹${KPIS.overdue} Cr`} delta="−2.1% vs Nov" up />
        <Kpi label="Collected (MTD)" value={`₹${KPIS.collectedMtd} Cr`} delta="+6.4% vs same day Nov" up />
        <Kpi label="Collection efficiency" value={`${KPIS.efficiency}%`} delta="+1.8 pts" up />
        <Kpi label="PTP kept rate" value={`${KPIS.ptpKept}%`} delta="−0.9 pts" />
        <Kpi label="Cost per ₹100 recovered" value={`₹${KPIS.costPerRecovery}`} delta="−₹0.20" up />
      </div>

      <div className="grid g-2-1" style={{ marginTop: 16 }}>
        <div className="card">
          <div className="card-head"><h3>Collected vs billed</h3><span className="sub">Weekly, ₹ lakh</span></div>
          <div className="card-body" style={{ height: 260 }}>
            <ResponsiveContainer>
              <AreaChart data={TREND} margin={{ left: -18, right: 6, top: 6 }}>
                <defs>
                  <linearGradient id="g1" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#0f3d3e" stopOpacity={0.18} /><stop offset="1" stopColor="#0f3d3e" stopOpacity={0} /></linearGradient>
                </defs>
                <CartesianGrid stroke="#eceae4" vertical={false} />
                <XAxis dataKey="week" tick={axis} axisLine={false} tickLine={false} />
                <YAxis tick={axis} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={{ borderRadius: 7, border: '1px solid #e6e5e0', fontSize: 12.5 }} />
                <Area type="monotone" dataKey="billed" stroke="#b9bdb9" strokeDasharray="4 4" fill="none" name="Billed" isAnimationActive={false} />
                <Area type="monotone" dataKey="collected" stroke="#0f3d3e" strokeWidth={2} fill="url(#g1)" name="Collected" isAnimationActive={false} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="card">
          <div className="card-head"><h3>Ageing by bucket</h3><span className="sub">Accounts</span></div>
          <div className="card-body" style={{ height: 260 }}>
            <ResponsiveContainer>
              <BarChart data={AGEING} margin={{ left: -18, right: 6, top: 6 }}>
                <CartesianGrid stroke="#eceae4" vertical={false} />
                <XAxis dataKey="bucket" tick={axis} axisLine={false} tickLine={false} />
                <YAxis tick={axis} axisLine={false} tickLine={false} />
                <Tooltip cursor={{ fill: '#f3f2ee' }} contentStyle={{ borderRadius: 7, border: '1px solid #e6e5e0', fontSize: 12.5 }} formatter={(v, _n, p) => [`${v} accounts · ₹${p.payload.amount} Cr`, `${p.payload.label} DPD`]} />
                <Bar dataKey="accounts" fill="#1d5c5e" radius={[4, 4, 0, 0]} barSize={34} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid g-3-2" style={{ marginTop: 16 }}>
        <div className="card">
          <div className="card-head"><h3>Broken promises to pay</h3><Link to="/queue" className="sub">View queue →</Link></div>
          <div className="table-wrap" style={{ marginTop: 10 }}>
            <table>
              <thead><tr><th>Borrower</th><th>Bucket</th><th className="r">Overdue</th><th>Score</th><th>Status</th></tr></thead>
              <tbody>
                {broken.map((c) => (
                  <tr key={c.id} className="link" onClick={() => nav(`/cases/${c.id}`)}>
                    <td><div className="cell-main">{c.borrower}</div><div className="cell-sub">{c.loanNo} · {c.city}</div></td>
                    <td><BucketBadge b={c.bucket} /></td>
                    <td className="r num">{inr(c.overdue)}</td>
                    <td><Score v={c.score} /></td>
                    <td><StatusBadge s={c.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        <div className="card">
          <div className="card-head"><h3>Borrower sentiment by state</h3><span className="sub">From notes and replies</span></div>
          <div className="card-body">
            {STATE_SENTIMENT.map((s) => (
              <div className="bar-row" key={s.state}>
                <span>{s.state}</span>
                <div className="stack-bar">
                  <i style={{ width: `${s.positive}%`, background: '#2f7a4f' }} />
                  <i style={{ width: `${s.neutral}%`, background: '#c9ccc8' }} />
                  <i style={{ width: `${s.negative}%`, background: '#b2412f' }} />
                </div>
                <span className="num muted" style={{ textAlign: 'right' }}>{s.cases.toLocaleString('en-IN')}</span>
              </div>
            ))}
            <div style={{ display: 'flex', gap: 14, fontSize: 12, color: 'var(--ink-3)', marginTop: 10 }}>
              <span><span className="dot" style={{ color: '#2f7a4f' }} /> Positive</span>
              <span><span className="dot" style={{ color: '#c9ccc8' }} /> Neutral</span>
              <span><span className="dot" style={{ color: '#b2412f' }} /> Negative</span>
            </div>
            <div className="muted" style={{ fontSize: 12.5, margin: '18px 0 4px' }}>Common themes this week</div>
            <div className="rows">
              {[['Salary delayed', 214, 'b-neutral'], ['Job loss / reduced income', 97, 'b-bad'], ['Medical expense', 61, 'b-warn'], ['Disputes EMI amount', 23, 'b-warn']].map(([t, n, b]) => (
                <div key={t as string} style={{ padding: '7px 0' }}><span style={{ flex: 1 }}>{t}</span><span className={`badge ${b} num`}>{n}</span></div>
              ))}
            </div>
          </div>
        </div>
      </div>
      <p className="footnote">All figures are generated for demonstration. No real borrower data.</p>
    </div>
  )
}

import { Info } from 'lucide-react'
import { LEADERBOARD } from '../data/mock'

export default function Agents() {
  const max = Math.max(...LEADERBOARD.map((a) => a.recovered))
  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Agent performance</h1>
          <p>December, month to date. Ranks use confirmed payments only, adjusted for case difficulty.</p>
        </div>
        <div className="btn-row"><select className="select"><option>All branches</option></select></div>
      </div>

      <div className="callout" style={{ marginBottom: 16, background: 'var(--info-soft)', borderColor: '#d3dfee', color: '#2d4c73' }}>
        <Info size={17} style={{ flex: 'none' }} />
        <div>Difficulty above 1.0 means the agent's cases were harder than average (higher DPD, more broken promises). Conduct flags (complaints, blocked actions) lower the rank.</div>
      </div>

      <div className="card">
        <div className="table-wrap">
          <table>
            <thead><tr><th>Rank</th><th>Agent</th><th>Recovered (₹ lakh)</th><th className="r">Cases</th><th className="r">PTP kept</th><th className="r">Difficulty</th><th className="r">Conduct flags</th></tr></thead>
            <tbody>
              {LEADERBOARD.map((a, i) => (
                <tr key={a.name}>
                  <td className="num" style={{ fontWeight: 600, width: 60 }}>{i + 1}</td>
                  <td><div className="cell-main">{a.name}</div><div className="cell-sub">{a.city}</div></td>
                  <td style={{ width: 280 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                      <div className="stack-bar" style={{ flex: 1 }}><i style={{ width: `${(a.recovered / max) * 100}%`, background: 'var(--brand-2)' }} /></div>
                      <span className="num" style={{ width: 38, textAlign: 'right' }}>{a.recovered.toFixed(2)}</span>
                    </div>
                  </td>
                  <td className="r num">{a.cases}</td>
                  <td className="r num">{a.ptpKept}%</td>
                  <td className="r num">{a.difficulty.toFixed(2)}</td>
                  <td className="r">{a.flags ? <span className="badge b-warn num">{a.flags}</span> : <span className="muted">0</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <p className="footnote">Each figure links to the confirmed events behind it in the full product. Demo data is synthetic.</p>
    </div>
  )
}

import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Filter, RefreshCw, UserPlus } from 'lucide-react'
import { CASES, inr, type Bucket } from '../data/mock'
import { BucketBadge, Score, StatusBadge } from '../components/ui'

type Ch = 'All' | 'Field' | 'Digital'

export default function Queue() {
  const nav = useNavigate()
  const [ch, setCh] = useState<Ch>('All')
  const [bucket, setBucket] = useState<'All' | Bucket>('All')
  const [city, setCity] = useState('All')
  const [page, setPage] = useState(0)
  const PER = 20
  const cities = useMemo(() => ['All', ...Array.from(new Set(CASES.map((c) => c.city)))], [])
  const rows = CASES.filter((c) => (ch === 'All' || c.channel === ch) && (bucket === 'All' || c.bucket === bucket) && (city === 'All' || c.city === city))
  const shown = rows.slice(page * PER, page * PER + PER)
  const pages = Math.max(1, Math.ceil(rows.length / PER))
  const field = CASES.filter((c) => c.channel === 'Field').length

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Case queue</h1>
          <p>Ranked by risk score. Score ≥ 55 goes to a field agent, below that to digital reminders.</p>
        </div>
        <div className="btn-row">
          <button className="btn"><RefreshCw size={15} />Re-score</button>
          <button className="btn primary"><UserPlus size={15} />Run allocation</button>
        </div>
      </div>

      <div className="card">
        <div className="toolbar">
          <div className="seg">
            {(['All', 'Field', 'Digital'] as Ch[]).map((v) => (
              <button key={v} className={ch === v ? 'on' : ''} onClick={() => { setCh(v); setPage(0) }}>
                {v}{v === 'Field' ? ` · ${field}` : v === 'Digital' ? ` · ${CASES.length - field}` : ` · ${CASES.length}`}
              </button>
            ))}
          </div>
          <select className="select" value={bucket} onChange={(e) => { setBucket(e.target.value as Bucket); setPage(0) }}>
            <option value="All">All buckets</option><option>SMA-0</option><option>SMA-1</option><option>SMA-2</option><option>NPA</option>
          </select>
          <select className="select" value={city} onChange={(e) => { setCity(e.target.value); setPage(0) }}>
            {cities.map((c) => <option key={c} value={c}>{c === 'All' ? 'All branches' : c}</option>)}
          </select>
          <button className="btn sm"><Filter size={13} />More filters</button>
          <span className="muted num" style={{ marginLeft: 'auto', fontSize: 12.5 }}>{rows.length} cases</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>#</th><th>Borrower</th><th>Score</th><th>Top reasons</th><th>Bucket</th><th className="r">Overdue</th><th>Route</th><th>Assigned</th><th>Status</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((c, i) => (
                <tr key={c.id} className="link" onClick={() => nav(`/cases/${c.id}`)}>
                  <td className="muted num">{page * PER + i + 1}</td>
                  <td><div className="cell-main">{c.borrower}</div><div className="cell-sub mono">{c.loanNo}</div></td>
                  <td><Score v={c.score} /></td>
                  <td style={{ maxWidth: 300 }}><div style={{ fontSize: 12.5 }}>{c.reasons[0]}</div><div className="cell-sub">{c.reasons.slice(1).join(' · ')}</div></td>
                  <td><BucketBadge b={c.bucket} /></td>
                  <td className="r num">{inr(c.overdue)}</td>
                  <td><span className={`badge ${c.channel === 'Field' ? 'b-brand' : 'b-info'}`}>{c.channel}</span></td>
                  <td>{c.agent ? <span>{c.agent}</span> : <span className="muted">{c.channel === 'Field' ? 'Unassigned' : 'Auto'}</span>}</td>
                  <td><StatusBadge s={c.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="toolbar" style={{ borderTop: '1px solid var(--line)', borderBottom: 0, justifyContent: 'space-between' }}>
          <span className="muted num" style={{ fontSize: 12.5 }}>Showing {rows.length ? page * PER + 1 : 0}–{Math.min(rows.length, (page + 1) * PER)} of {rows.length}</span>
          <div className="btn-row">
            <button className="btn sm" disabled={page === 0} onClick={() => setPage(page - 1)}>Previous</button>
            <button className="btn sm" disabled={page >= pages - 1} onClick={() => setPage(page + 1)}>Next</button>
          </div>
        </div>
      </div>
    </div>
  )
}

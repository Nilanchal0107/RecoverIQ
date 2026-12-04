import type { Bucket, CaseStatus } from '../data/mock'

export function BucketBadge({ b }: { b: Bucket }) {
  const cls = b === 'SMA-0' ? 'b-neutral' : b === 'SMA-1' ? 'b-warn' : b === 'SMA-2' ? 'b-bad' : 'b-bad'
  return <span className={`badge ${cls}`}>{b}</span>
}

export function StatusBadge({ s }: { s: CaseStatus }) {
  const map: Record<CaseStatus, string> = { Open: 'b-neutral', PTP: 'b-info', 'Broken PTP': 'b-bad', Paid: 'b-ok', Dispute: 'b-warn' }
  return <span className={`badge ${map[s]}`}><span className="dot" />{s}</span>
}

export function Score({ v }: { v: number }) {
  const color = v >= 70 ? 'var(--bad)' : v >= 55 ? 'var(--accent)' : v >= 35 ? 'var(--warn)' : 'var(--ok)'
  return (
    <span className="score num">
      <b style={{ width: 22, textAlign: 'right' }}>{v}</b>
      <span className="score-bar"><i style={{ width: `${v}%`, background: color }} /></span>
    </span>
  )
}

export function Kpi({ label, value, delta, up }: { label: string; value: string; delta: string; up?: boolean }) {
  return (
    <div className="card kpi">
      <div className="label">{label}</div>
      <div className="value num">{value}</div>
      <div className={`delta num ${up ? 'up' : 'down'}`}>{delta}</div>
    </div>
  )
}

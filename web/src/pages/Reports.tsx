import { useMemo, useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import type { Me } from '../api'
import { demoReports } from '../data/demo'
import { formatInrFromPaise, formatShortDate } from '../lib/format'

/** Daily reports. Sample data only, shown in demo mode: the API has no report operation. */
export default function Reports() {
  const me = useOutletContext<Me | undefined>()
  const lender = me?.lender
  const reports = useMemo(
    () => (lender?.demo_mode ? demoReports(lender.simulated_now ?? new Date().toISOString()) : []),
    [lender?.demo_mode, lender?.simulated_now],
  )
  const [day, setDay] = useState(0)
  const report = reports[day]

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Daily reports</h1>
          <p>Collections and field work for each of the last 7 days. Select a day to see it by agent.</p>
        </div>
        {report && <span className="demo-tag">Synthetic data</span>}
      </div>

      {!report && me && <p className="muted">No daily reports yet.</p>}
      {report && (
        <>
          <section className="card" style={{ marginBottom: 16 }}>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Report</th>
                    <th className="r">Confirmed collected</th>
                    <th className="r">Payments</th>
                    <th className="r">Visits</th>
                    <th className="r">Calls</th>
                    <th className="r">Promises to pay</th>
                    <th>Compliance</th>
                  </tr>
                </thead>
                <tbody>
                  {reports.map((r, i) => (
                    <tr key={r.date} className="link" onClick={() => setDay(i)}>
                      <td>
                        <button type="button" className={i === day ? 'btn sm primary' : 'btn sm'} aria-pressed={i === day}>
                          {formatShortDate(r.date)}
                        </button>
                        {i === 0 && <span className="muted"> Today so far</span>}
                      </td>
                      <td className="r num">{formatInrFromPaise(r.paise)}</td>
                      <td className="r num">{r.payments}</td>
                      <td className="r num">{r.visits}</td>
                      <td className="r num">{r.calls}</td>
                      <td className="r num">{r.promises}</td>
                      <td>
                        <Flags n={r.flags} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="card">
            <div className="card-head">
              <h3>By agent · {formatShortDate(report.date)}</h3>
              <span className="sub num">{formatInrFromPaise(report.paise)} confirmed</span>
            </div>
            <div className="table-wrap" style={{ marginTop: 10 }}>
              <table>
                <thead>
                  <tr>
                    <th>Agent</th>
                    <th className="r">Confirmed collected</th>
                    <th className="r">Payments</th>
                    <th className="r">Visits</th>
                    <th className="r">Calls</th>
                    <th className="r">Promises to pay</th>
                    <th>Compliance</th>
                  </tr>
                </thead>
                <tbody>
                  {report.agents.map((a) => (
                    <tr key={a.agent}>
                      <td>
                        <div className="cell-main">{a.agent}</div>
                        <div className="cell-sub">{a.branch}</div>
                      </td>
                      <td className="r num">{formatInrFromPaise(a.paise)}</td>
                      <td className="r num">{a.payments}</td>
                      <td className="r num">{a.visits}</td>
                      <td className="r num">{a.calls}</td>
                      <td className="r num">{a.promises}</td>
                      <td>
                        <Flags n={a.flags} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
          <p className="footnote">Demo data is synthetic. Only confirmed payments count as collected.</p>
        </>
      )}
    </div>
  )
}

function Flags({ n }: { n: number }) {
  return n ? <span className="badge b-warn num">{n} visit flagged</span> : <span className="badge b-ok">Clear</span>
}

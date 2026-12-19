import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { FlaskConical, TriangleAlert } from 'lucide-react'
import { listDemoInbox, type DemoOtp, type InboxMessage } from '../api'
import { formatErrorMessage, formatIstDateTime } from '../lib/format'

// W18 Demo inbox (R08-BR8): the messages of the reader's cases that did not go out, SIMULATED or FAILED.
export default function DemoInbox() {
  const [items, setItems] = useState<InboxMessage[]>([])
  const [otps, setOtps] = useState<DemoOtp[]>([])
  const [cursor, setCursor] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async (after?: string) => {
    setLoading(true)
    try {
      const page = await listDemoInbox(after)
      setItems((previous) => (after ? [...previous, ...page.items] : page.items))
      if (!after) setOtps(page.otps)
      setCursor(page.next_cursor)
    } catch (err) {
      setError(formatErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [])
  useEffect(() => {
    load()
  }, [load])

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Demo inbox — not sent</h1>
          <p>These messages were simulated, or the channel failed. No borrower received them.</p>
        </div>
      </div>
      {error && (
        <div className="callout bad" role="alert">
          <div>{error}</div>
        </div>
      )}
      {otps.length > 0 && (
        <div className="card">
          <div className="card-body">
            <h2>Agent sign-in codes — not sent</h2>
            <p className="muted">Each code registers the agent app on a phone. It works for 10 minutes, once (R17-BR6).</p>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Time</th>
                  <th>Agent</th>
                  <th>Code</th>
                  <th>Expires</th>
                </tr>
              </thead>
              <tbody>
                {otps.map((o) => (
                  <tr key={o.id}>
                    <td>{formatIstDateTime(o.at)}</td>
                    <td>
                      {o.agent}
                      <div className="cell-sub mono">{o.phone}</div>
                    </td>
                    <td className="mono">{o.otp}</td>
                    <td>{formatIstDateTime(o.expires_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
      <div className="card">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Time</th>
                <th>Borrower</th>
                <th>Channel</th>
                <th>Template</th>
                <th>Message</th>
              </tr>
            </thead>
            <tbody>
              {items.map((m) => (
                <tr key={m.id}>
                  <td>{formatIstDateTime(m.at)}</td>
                  <td>
                    <Link to={`/cases/${m.case_id}`}>{m.borrower.name}</Link>
                    <div className="cell-sub mono">{m.channel === 'EMAIL' ? m.borrower.email : m.borrower.phone}</div>
                  </td>
                  <td>
                    {m.status === 'FAILED' ? (
                      <span className="badge b-bad">
                        <TriangleAlert size={12} />
                        {m.channel} · Failed
                      </span>
                    ) : (
                      <span className="badge b-neutral">
                        <FlaskConical size={12} />
                        {m.channel} · Simulated
                      </span>
                    )}
                  </td>
                  <td className="mono">
                    {m.template_key} · {m.language}
                  </td>
                  <td style={{ minWidth: 280, whiteSpace: 'normal', overflowWrap: 'anywhere' }}>{m.text}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!items.length && !error && <p className="card-body muted">{loading ? 'Loading…' : 'No messages yet.'}</p>}
        {cursor && (
          <div className="card-body">
            <button className="btn" disabled={loading} onClick={() => load(cursor)}>
              Load more
            </button>
          </div>
        )}
      </div>
    </div>
  )
}

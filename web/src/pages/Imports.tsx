import { useEffect, useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import { runSentiment, setSimulatedTime, uploadImport, type ImportResult, type Me } from '../api'
import {
  formatErrorMessage,
  formatIstDateTime,
  istLocalInputToIso,
  toIstLocalInput,
} from '../lib/format'

function displayTime(value: string | null | undefined): string {
  return value ? formatIstDateTime(value) : 'Following real time'
}

export default function Imports() {
  const me = useOutletContext<Me | undefined>()
  const [file, setFile] = useState<File | null>(null)
  const [asOfDate, setAsOfDate] = useState('')
  const [batch, setBatch] = useState<ImportResult | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [simInput, setSimInput] = useState(() => toIstLocalInput(me?.lender?.simulated_now))
  const [currentSimulated, setCurrentSimulated] = useState<string | null>(me?.lender?.simulated_now ?? null)
  const [timeMessage, setTimeMessage] = useState('')
  const canImport = !!me?.permissions.includes('O26')
  const canSetTime = !!me?.permissions.includes('O44') && !!me?.lender?.demo_mode
  const canRunSentiment = !!me?.permissions.includes('O78') && !!me?.lender?.demo_mode
  const [sentimentMessage, setSentimentMessage] = useState('')

  useEffect(() => {
    setCurrentSimulated(me?.lender?.simulated_now ?? null)
    setSimInput(toIstLocalInput(me?.lender?.simulated_now))
  }, [me?.lender?.simulated_now])

  async function submit() {
    if (!file) return
    setError('')
    setBatch(null)
    setBusy(true)
    try {
      setBatch(await uploadImport(file, asOfDate))
    } catch (cause) {
      setError(formatErrorMessage(cause, 'Import failed.'))
    } finally {
      setBusy(false)
    }
  }

  async function saveSimulatedTime(clear = false) {
    setTimeMessage('')
    try {
      const value = clear ? null : istLocalInputToIso(simInput)
      const result = await setSimulatedTime(value)
      window.dispatchEvent(new CustomEvent('recoveriq:sim-time', { detail: result.simulated_now }))
      setCurrentSimulated(result.simulated_now)
      setSimInput(toIstLocalInput(result.simulated_now))
      setTimeMessage(`Simulated time: ${displayTime(result.simulated_now)}`)
    } catch (cause) {
      setTimeMessage(formatErrorMessage(cause, 'Could not update simulated time.'))
    }
  }

  async function runSentimentNow() {
    setSentimentMessage('Running…')
    try {
      const r = await runSentiment()
      setSentimentMessage(
        r.ran ? `Sentiment batch done: ${r.new_signals ?? 0} new signals.` : 'Not run: speech-to-text is running.',
      )
    } catch (cause) {
      setSentimentMessage(formatErrorMessage(cause, 'Could not run the sentiment batch.'))
    }
  }

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Import cases</h1>
          <p>Upload a lender case file. All prototype imports are synthetic.</p>
        </div>
        <span className="demo-tag">Synthetic data</span>
      </div>

      {canSetTime && (
        <section className="card import-card">
          <div className="card-head">
            <h3>Demo clock</h3>
            <span className="sub">Current: {displayTime(currentSimulated)}</span>
          </div>
          <div className="card-body import-controls">
            <label>
              Set simulated date and time
              <input
                type="datetime-local"
                value={simInput}
                onChange={(event) => setSimInput(event.target.value)}
              />
            </label>
            <div className="btn-row">
              <button className="btn primary" disabled={!simInput} onClick={() => saveSimulatedTime()}>
                Set time
              </button>
              <button className="btn" onClick={() => saveSimulatedTime(true)}>
                Use real time
              </button>
            </div>
            <div className="callout" role="note">
              <div>
                <b>The purge runs when you set the time.</b> A move of 6 months or more deletes recordings, voice notes and
                old borrower details for good. You cannot get them back (R16-BR2).
              </div>
            </div>
            <p role="status" className="muted">
              {timeMessage}
            </p>
          </div>
        </section>
      )}

      {canRunSentiment && (
        <section className="card import-card">
          <div className="card-head">
            <h3>Demo jobs</h3>
            <span className="sub">W15 demo panel (R19-BR6)</span>
          </div>
          <div className="card-body import-controls">
            <div className="btn-row">
              <button className="btn" onClick={() => void runSentimentNow()}>
                Run sentiment now
              </button>
            </div>
            <p role="status" className="muted">
              {sentimentMessage}
            </p>
          </div>
        </section>
      )}

      {canImport && (
        <section className="card import-card">
          <div className="card-head">
            <h3>Case file</h3>
            <span className="sub">CSV or JSON · maximum 10 MB</span>
          </div>
          <div className="card-body import-controls">
            <label>
              File
              <input
                type="file"
                accept=".csv,.json,application/json,text/csv"
                onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              />
            </label>
            <label>
              As-of date (optional)
              <input type="date" value={asOfDate} onChange={(event) => setAsOfDate(event.target.value)} />
            </label>
            <button className="btn primary" disabled={!file || busy} onClick={submit}>
              {busy ? 'Importing…' : 'Import file'}
            </button>
            {error && (
              <p className="b-bad" role="alert">
                {error}
              </p>
            )}
          </div>
        </section>
      )}

      {batch && (
        <section className="card import-card" aria-live="polite">
          <div className="card-head">
            <h3>Import results</h3>
            <span className="demo-tag">Synthetic data</span>
          </div>
          <div className="card-body">
            <p>
              Batch <code>{batch.id}</code> · {batch.state}
            </p>
            <div className="import-counts">
              <span>
                Created <b>{batch.created_count}</b>
              </span>
              <span>
                Updated <b>{batch.updated_count}</b>
              </span>
              <span>
                Unchanged <b>{batch.unchanged_count}</b>
              </span>
              <span>
                Closed <b>{batch.closed_count}</b>
              </span>
            </div>
            <h4>Rejected rows ({batch.rejected.length})</h4>
            {batch.rejected.length === 0 ? (
              <p className="muted">No rejected rows.</p>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Row</th>
                      <th>Reason</th>
                    </tr>
                  </thead>
                  <tbody>
                    {batch.rejected.map((item, index) => (
                      <tr key={`${item.row}-${index}`}>
                        <td>{item.row}</td>
                        <td>{item.error}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </section>
      )}
    </div>
  )
}

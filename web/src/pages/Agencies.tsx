import { FormEvent, useCallback, useEffect, useState } from 'react'
import { Download } from 'lucide-react'
import { agenciesCsv, changeAgency, createAgency, listAgencies, type Agency, type AgencyFields } from '../api'
import { formatErrorMessage, formatIstDateTime } from '../lib/format'

// W17 Agencies (CR-13, R15-BR10): the agency master list, its CSV export, and a reminder when a change is
// 7 days old, so the lender can update the public list in time. L1 only.
export default function Agencies() {
  const [agencies, setAgencies] = useState<Agency[]>([])
  const [editing, setEditing] = useState<Agency | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(
    () => listAgencies().then(setAgencies).catch((err) => setError(formatErrorMessage(err))),
    [],
  )
  useEffect(() => {
    load()
  }, [load])

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = e.currentTarget
    const data = new FormData(form)
    const text = (key: string) => String(data.get(key) ?? '').trim()
    const body: AgencyFields = {
      name: text('name'),
      type: text('type') as AgencyFields['type'],
      correspondence_address: text('correspondence_address'),
      engagement_start: text('engagement_start'),
      engagement_end: text('engagement_end') || null,
      purpose: text('purpose'),
    }
    setBusy(true)
    setError('')
    try {
      await (editing ? changeAgency(editing.id, body) : createAgency(body))
      setEditing(null)
      form.reset()
      await load()
    } catch (err) {
      setError(formatErrorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  async function exportCsv() {
    setError('')
    try {
      const url = URL.createObjectURL(await agenciesCsv())
      const link = Object.assign(document.createElement('a'), { href: url, download: 'agencies.csv' })
      link.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setError(formatErrorMessage(err))
    }
  }

  const due = agencies.filter((a) => a.reminder_due)
  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Agencies</h1>
          <p>Recovery agencies the lender engages. The published list must follow every change within 7 days (CR-13).</p>
        </div>
        <button className="btn" onClick={exportCsv}>
          <Download size={15} />
          Export CSV
        </button>
      </div>

      {due.length > 0 && (
        <div className="callout" role="status">
          <div>
            Reminder: {due.map((a) => a.name).join(', ')} changed 7 or more days ago. Update the list on the lender&apos;s
            website, then export it again.
          </div>
        </div>
      )}
      {error && (
        <div className="callout bad" role="alert">
          <div>{error}</div>
        </div>
      )}

      <section className="card import-card">
        <div className="card-head">
          <h3>{editing ? `Edit ${editing.name}` : 'Add an agency'}</h3>
        </div>
        <form key={editing?.id ?? 'new'} className="card-body import-controls" onSubmit={submit}>
          <label>
            Name
            <input name="name" required defaultValue={editing?.name} />
          </label>
          <label>
            Type
            <select name="type" defaultValue={editing?.type ?? 'CORPORATE'}>
              <option value="CORPORATE">Corporate</option>
              <option value="INDIVIDUAL">Individual</option>
            </select>
          </label>
          <label>
            Correspondence address
            <input name="correspondence_address" required defaultValue={editing?.correspondence_address} />
          </label>
          <label>
            Engagement start
            <input name="engagement_start" type="date" required defaultValue={editing?.engagement_start} />
          </label>
          <label>
            Engagement end
            <input name="engagement_end" type="date" defaultValue={editing?.engagement_end ?? ''} />
          </label>
          <label>
            Purpose
            <input name="purpose" required defaultValue={editing?.purpose} />
          </label>
          <div className="btn-row">
            <button className="btn primary" disabled={busy}>
              {editing ? 'Save change' : 'Add agency'}
            </button>
            {editing && (
              <button type="button" className="btn" onClick={() => setEditing(null)}>
                Cancel
              </button>
            )}
          </div>
        </form>
      </section>

      <section className="card">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Type</th>
                <th>Correspondence address</th>
                <th>Engagement</th>
                <th>Purpose</th>
                <th>Last change</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {agencies.map((a) => (
                <tr key={a.id}>
                  <td className="cell-main">{a.name}</td>
                  <td>{a.type === 'CORPORATE' ? 'Corporate' : 'Individual'}</td>
                  <td>{a.correspondence_address}</td>
                  <td>
                    {a.engagement_start} to {a.engagement_end ?? 'present'}
                  </td>
                  <td>{a.purpose}</td>
                  <td>
                    {formatIstDateTime(a.changed_at)}
                    {a.reminder_due && <span className="badge b-bad"> Update the list</span>}
                  </td>
                  <td>
                    <button className="btn sm" onClick={() => setEditing(a)}>
                      Edit
                    </button>
                  </td>
                </tr>
              ))}
              {agencies.length === 0 && (
                <tr>
                  <td colSpan={7} className="muted">
                    No agencies yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}

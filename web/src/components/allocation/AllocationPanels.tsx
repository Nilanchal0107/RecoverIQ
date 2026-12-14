import { useState, type FormEvent } from 'react'
import { reassignCase, setCapacity, setPostedOn, type AgentLoad, type Attention, type NoticeChannel } from '../../api'
import { formatErrorMessage, formatIstDateTime } from '../../lib/format'

// W05 panels (R04): an agent's load and certificate, the letter's posting date, and the manual reassignment.
const DAY_MS = 86_400_000

function certText(a: AgentLoad): { text: string; warn: boolean } {
  if (!a.eligible) return { text: 'Cert ✗', warn: true }
  if (a.cert_valid_until && new Date(a.cert_valid_until) >= new Date()) return { text: 'Cert ✓', warn: false }
  const days = a.grace_ends ? Math.ceil((new Date(a.grace_ends).getTime() - Date.now()) / DAY_MS) : 0
  return { text: `⚠ grace ends in ${days} days`, warn: days <= 30 } // R15-BR7
}

export function AgentRow({ agent, editable, onSaved }: { agent: AgentLoad; editable: boolean; onSaved: () => void }) {
  const [capacity, setCap] = useState(String(agent.capacity))
  const [error, setError] = useState('')
  const cert = certText(agent)
  const full = agent.open_cases >= agent.capacity

  async function save() {
    setError('')
    try {
      await setCapacity(agent.id, Number(capacity))
      onSaved()
    } catch (err) {
      setError(formatErrorMessage(err))
    }
  }

  return (
    <tr>
      <td>
        <div className="cell-main">{agent.name}</div>
        <div className="cell-sub" style={cert.warn ? { color: 'var(--warn)' } : undefined}>
          {cert.text} · {agent.skills.join(', ')}
        </div>
        {error && <div style={{ color: 'var(--bad)' }}>{error}</div>}
      </td>
      <td className="r num">
        {agent.open_cases}/
        {editable ? (
          <input
            aria-label={`Capacity of ${agent.name}`}
            type="number"
            min={0}
            style={{ width: 56 }}
            value={capacity}
            onChange={(e) => setCap(e.target.value)}
            onBlur={() => capacity !== String(agent.capacity) && save()}
          />
        ) : (
          agent.capacity
        )}
        {full && <div className="cell-sub">Full</div>}
      </td>
    </tr>
  )
}

export function PostedOn({ allocationId, allowed, onSaved }: { allocationId: string; allowed: boolean; onSaved: () => void }) {
  const [day, setDay] = useState('')
  const [done, setDone] = useState<string | null>(null)
  const [error, setError] = useState('')
  if (done) return <>Letter posted · visitable from {formatIstDateTime(done)}</>
  if (!allowed) return <>Letter: waiting for the branch L2 to enter the posting date</>
  return (
    <span>
      Letter posted on{' '}
      <input type="date" aria-label="Posting date" value={day} onChange={(e) => setDay(e.target.value)} />{' '}
      <button
        className="btn"
        disabled={!day}
        onClick={async () => {
          try {
            setDone((await setPostedOn(allocationId, day)).visitable_from)
            onSaved()
          } catch (err) {
            setError(formatErrorMessage(err))
          }
        }}
      >
        Save
      </button>
      {error && <span style={{ color: 'var(--bad)' }}> {error}</span>}
    </span>
  )
}

export function ReassignModal({
  item,
  agents,
  onClose,
  onDone,
}: {
  item: Attention
  agents: AgentLoad[]
  onClose: () => void
  onDone: () => void
}) {
  const [agent, setAgent] = useState(agents[0]?.id ?? '')
  const [reason, setReason] = useState('')
  const [channel, setChannel] = useState<NoticeChannel>('SMS')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await reassignCase({ case_id: item.case_id, version: item.case_version, agent_id: agent, reason, notice_channel: channel })
      onDone()
    } catch (err) {
      setError(formatErrorMessage(err)) // 422 names the failed filter; 409 means someone else moved it first
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Reassign case">
      <form className="card card-body modal" onSubmit={submit}>
        <h3>Reassign ••••{item.loan_account_last4}</h3>
        <p className="muted">Active at once. The borrower is sent the new agent&apos;s details (R04-BR12).</p>
        <label>
          Agent
          <select className="select" value={agent} onChange={(e) => setAgent(e.target.value)}>
            {agents.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name} · {a.open_cases}/{a.capacity}
              </option>
            ))}
          </select>
        </label>
        <label>
          Notice
          <select className="select" value={channel} onChange={(e) => setChannel(e.target.value as NoticeChannel)}>
            <option value="SMS">SMS</option>
            <option value="EMAIL">Email</option>
            <option value="POST">Letter</option>
          </select>
        </label>
        <label>
          Reason
          <input required maxLength={500} value={reason} onChange={(e) => setReason(e.target.value)} />
        </label>
        {error && (
          <div role="alert" style={{ color: 'var(--bad)' }}>
            {error}
          </div>
        )}
        <div className="btn-row" style={{ justifyContent: 'flex-end' }}>
          <button type="button" className="btn" onClick={onClose}>
            Cancel
          </button>
          <button className="btn primary" disabled={busy || !agent || !reason.trim()}>
            {busy ? 'Moving…' : 'Reassign'}
          </button>
        </div>
      </form>
    </div>
  )
}

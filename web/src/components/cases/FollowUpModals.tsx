import { FormEvent, ReactNode, useState } from 'react'
import {
  DISPUTE_LABEL,
  cancelPromise,
  raiseDispute,
  recordPromise,
  type DisputeType,
} from '../../api'
import { formatErrorMessage, formatInrFromPaise, istDate } from '../../lib/format'

/** One dialog with a form: it shows the server message and stays open when the action fails. */
export function FormModal({
  title,
  action,
  disabled,
  onSubmit,
  onDone,
  onClose,
  children,
}: {
  title: string
  action: string
  disabled?: boolean
  onSubmit: () => Promise<unknown>
  onDone: () => void
  onClose: () => void
  children: ReactNode
}) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      await onSubmit()
      onClose()
    } catch (err) {
      setError(formatErrorMessage(err))
    } finally {
      setBusy(false)
      onDone() // also after an error: a stale version needs the new case
    }
  }

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label={title}>
      <form className="card card-body modal" onSubmit={submit}>
        <h3>{title}</h3>
        {children}
        {error && (
          <div role="alert" style={{ color: 'var(--bad)' }}>
            {error}
          </div>
        )}
        <div className="btn-row" style={{ justifyContent: 'flex-end' }}>
          <button type="button" className="btn" onClick={onClose}>
            Back
          </button>
          <button className="btn primary" disabled={busy || disabled}>
            {busy ? 'Saving…' : action}
          </button>
        </div>
      </form>
    </div>
  )
}

type CaseModalProps = { caseId: string; version: number; onDone: () => void; onClose: () => void }

/** O52 (R11-BR1): from ₹1 to the overdue amount, due from today to 30 days ahead. */
export function PromiseModal({
  caseId,
  version,
  overdue,
  replaces,
  now,
  onDone,
  onClose,
}: CaseModalProps & { overdue: number; replaces: boolean; now: number }) {
  const [rupees, setRupees] = useState(String(overdue / 100))
  const [due, setDue] = useState(istDate(now, 3))
  const [words, setWords] = useState('')
  return (
    <FormModal
      title="Record promise"
      action="Save promise"
      disabled={!rupees || !due}
      onDone={onDone}
      onClose={onClose}
      onSubmit={() =>
        recordPromise(caseId, {
          version,
          amount: Math.round(Number(rupees) * 100),
          due_date: due,
          borrower_words: words.trim() || undefined,
        })
      }
    >
      {replaces && <p className="muted">This promise replaces the open promise.</p>}
      <label>
        Amount (₹, up to {formatInrFromPaise(overdue)})
        <input
          required
          type="number"
          min={1}
          max={overdue / 100}
          step="0.01"
          value={rupees}
          onChange={(e) => setRupees(e.target.value)}
        />
      </label>
      <label>
        Due date
        <input
          required
          type="date"
          min={istDate(now)}
          max={istDate(now, 30)}
          value={due}
          onChange={(e) => setDue(e.target.value)}
        />
      </label>
      <label>
        Borrower's words (optional)
        <input maxLength={1000} value={words} onChange={(e) => setWords(e.target.value)} />
      </label>
    </FormModal>
  )
}

/** O53 (R21-BR2): the reason goes into the audit log. */
export function CancelPromiseModal({
  promiseId,
  version,
  onDone,
  onClose,
}: Omit<CaseModalProps, 'caseId'> & { promiseId: string }) {
  const [reason, setReason] = useState('')
  return (
    <FormModal
      title="Cancel promise"
      action="Cancel promise"
      disabled={!reason.trim()}
      onDone={onDone}
      onClose={onClose}
      onSubmit={() => cancelPromise(promiseId, { version, reason: reason.trim() })}
    >
      <p className="muted">The audit log keeps your reason. Do not write personal details in it.</p>
      <label>
        Reason
        <input required maxLength={1000} value={reason} onChange={(e) => setReason(e.target.value)} />
      </label>
    </FormModal>
  )
}

/** O54 (R11-BR7, R11-BR8): the case becomes Disputed and reminders stop. */
export function DisputeModal({ caseId, version, onDone, onClose }: CaseModalProps) {
  const [type, setType] = useState<DisputeType>('PAID_CLAIM')
  const [note, setNote] = useState('')
  const needsNote = type === 'OTHER'
  return (
    <FormModal
      title="Raise dispute"
      action="Raise dispute"
      disabled={needsNote && !note.trim()}
      onDone={onDone}
      onClose={onClose}
      onSubmit={() => raiseDispute(caseId, { version, type, note: note.trim() || undefined })}
    >
      <p className="muted">
        Reminders stop until the dispute is resolved.
        {type === 'AGENT_CONDUCT' && ' The agent of this case also may not contact the borrower.'}
      </p>
      <label>
        Type
        <select className="select" value={type} onChange={(e) => setType(e.target.value as DisputeType)}>
          {Object.entries(DISPUTE_LABEL).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </label>
      <label>
        Note {needsNote ? '(required for Other)' : '(optional)'}
        <input required={needsNote} maxLength={2000} value={note} onChange={(e) => setNote(e.target.value)} />
      </label>
    </FormModal>
  )
}

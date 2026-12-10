import { FormEvent } from 'react'
import type { UnmaskField } from '../../api'

const FIELD_LABEL: Record<UnmaskField, string> = {
  PHONE: 'Phone number',
  EMAIL: 'Email address',
  LOAN_ACCOUNT_NO: 'Loan account number',
}

export function UnmaskModal({
  field,
  reason,
  error,
  busy,
  onReasonChange,
  onSubmit,
  onClose,
}: {
  field: UnmaskField
  reason: string
  error: string
  busy: boolean
  onReasonChange: (value: string) => void
  onSubmit: (event: FormEvent) => void
  onClose: () => void
}) {
  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Unmask personal field">
      <form className="card card-body modal" onSubmit={onSubmit}>
        <h3>Unmask {FIELD_LABEL[field]}</h3>
        <p className="muted">
          This action is recorded in the audit log with your reason. The value is not cached on this device.
        </p>
        <label>
          Reason
          <input
            required
            maxLength={500}
            placeholder="e.g. Borrower asked for a callback"
            value={reason}
            onChange={(e) => onReasonChange(e.target.value)}
          />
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
          <button className="btn primary" disabled={busy || !reason.trim()}>
            {busy ? 'Unmasking…' : 'Unmask'}
          </button>
        </div>
      </form>
    </div>
  )
}

export function CloseCaseModal({
  closeReason,
  note,
  error,
  busy,
  onCloseReasonChange,
  onNoteChange,
  onSubmit,
  onClose,
}: {
  closeReason: 'SETTLED' | 'WRITTEN_OFF'
  note: string
  error: string
  busy: boolean
  onCloseReasonChange: (value: 'SETTLED' | 'WRITTEN_OFF') => void
  onNoteChange: (value: string) => void
  onSubmit: (event: FormEvent) => void
  onClose: () => void
}) {
  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Close case">
      <form className="card card-body modal" onSubmit={onSubmit}>
        <h3>Close case</h3>
        <p className="muted">Closed cases cannot be reopened by user actions (R21-BR5).</p>
        <label>
          Close reason
          <select
            className="select"
            value={closeReason}
            onChange={(e) => onCloseReasonChange(e.target.value as 'SETTLED' | 'WRITTEN_OFF')}
          >
            <option value="SETTLED">Settled</option>
            <option value="WRITTEN_OFF">Written off</option>
          </select>
        </label>
        <label>
          Note
          <input
            required
            maxLength={500}
            placeholder="Approval reference"
            value={note}
            onChange={(e) => onNoteChange(e.target.value)}
          />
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
          <button className="btn primary danger" disabled={busy || !note.trim()}>
            {busy ? 'Closing…' : 'Close case'}
          </button>
        </div>
      </form>
    </div>
  )
}

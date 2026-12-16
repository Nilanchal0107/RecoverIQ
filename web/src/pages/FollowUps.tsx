import { useCallback, useEffect, useState } from 'react'
import { Link, useOutletContext } from 'react-router-dom'
import { AlertTriangle } from 'lucide-react'
import {
  CAUSE_LABEL,
  DISPUTE_LABEL,
  actOnEscalation,
  closeEscalation,
  listDisputes,
  listEscalations,
  resolveDispute,
  type DisputeItem,
  type DisputeOutcome,
  type DisputeType,
  type EscalationCause,
  type EscalationItem,
  type Me,
} from '../api'
import { FormModal } from '../components/cases/FollowUpModals'
import { formatErrorMessage, formatIstDateTime } from '../lib/format'

type Row = ({ kind: 'ESCALATION' } & EscalationItem) | ({ kind: 'DISPUTE' } & DisputeItem)
type Cursors = { escalations: string | null; disputes: string | null }

const DAY = 86_400_000
// R11-BR5: what an L2 manager can do about a case that does not move.
const SUGGESTED = ['Reallocate the case to another agent', 'Refer for restructuring', 'Refer to legal, per lender policy']

const isDone = (r: Row) => r.state !== 'OPEN' && r.state !== 'ACTIONED'
const order = (r: Row) => (r.state === 'OPEN' ? 0 : r.state === 'ACTIONED' ? 1 : 2)

/** W07 Escalations and disputes (R11-BR5, BR6, BR8; O14, O15, O72, O71, O16). */
export default function FollowUps() {
  const me = useOutletContext<Me | undefined>()
  const [type, setType] = useState('ALL') // ALL, E, D, E:<cause> or D:<type>
  const [mine, setMine] = useState(false)
  const [age, setAge] = useState<'ANY' | 'NEAR' | 'LATE'>('ANY')
  const [done, setDone] = useState(false)
  const [rows, setRows] = useState<Row[]>([])
  const [cursors, setCursors] = useState<Cursors>({ escalations: null, disputes: null })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [dialog, setDialog] = useState<Row | null>(null)

  const load = useCallback(
    async (more?: Cursors) => {
      setError('')
      const [group, value] = type.split(':')
      const owner = mine ? ('me' as const) : undefined
      const wants = (g: string, cursor: string | null | undefined) => (group === 'ALL' || group === g) && (!more || !!cursor)
      try {
        const [esc, disp] = await Promise.all([
          wants('E', more?.escalations)
            ? listEscalations({ owner, cause: value as EscalationCause, cursor: more?.escalations ?? undefined })
            : null,
          wants('D', more?.disputes)
            ? listDisputes({ owner, type: value as DisputeType, cursor: more?.disputes ?? undefined })
            : null,
        ])
        const next: Row[] = [
          ...(esc?.items ?? []).map((x) => ({ kind: 'ESCALATION' as const, ...x })),
          ...(disp?.items ?? []).map((x) => ({ kind: 'DISPUTE' as const, ...x })),
        ]
        setRows((old) =>
          [...(more ? old : []), ...next].sort(
            (a, b) => order(a) - order(b) || Date.parse(a.due_at) - Date.parse(b.due_at),
          ),
        )
        setCursors({ escalations: esc?.next_cursor ?? null, disputes: disp?.next_cursor ?? null })
      } catch (err) {
        setError(formatErrorMessage(err, 'Could not load the list.'))
      } finally {
        setLoading(false)
      }
    },
    [type, mine],
  )

  useEffect(() => {
    void load()
  }, [load, me?.lender?.simulated_now]) // a new demo time can break a promise

  const now = me?.lender?.simulated_now ? Date.parse(me.lender.simulated_now) : Date.now()
  const isNear = (r: Row) => r.state === 'OPEN' && Date.parse(r.due_at) - now < DAY
  const shown = rows.filter(
    (r) => isDone(r) === done && (age === 'ANY' || (age === 'LATE' ? r.overdue : isNear(r))),
  )

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Escalations and disputes</h1>
          <p>Work that needs a manager. Late escalations move up after 3 days, late disputes after 7 days.</p>
        </div>
      </div>

      {error && (
        <div className="callout bad" role="alert">
          <div>{error}</div>
        </div>
      )}

      <div className="card import-card">
        <div className="toolbar">
          <div className="seg" role="group" aria-label="State">
            <button type="button" className={done ? '' : 'on'} onClick={() => setDone(false)}>
              To do
            </button>
            <button type="button" className={done ? 'on' : ''} onClick={() => setDone(true)}>
              Done
            </button>
          </div>
          <select className="select" aria-label="Type" value={type} onChange={(e) => setType(e.target.value)}>
            <option value="ALL">All types</option>
            <optgroup label="Escalations">
              <option value="E">All escalations</option>
              {Object.entries(CAUSE_LABEL).map(([value, label]) => (
                <option key={value} value={`E:${value}`}>
                  {label}
                </option>
              ))}
            </optgroup>
            <optgroup label="Disputes">
              <option value="D">All disputes</option>
              {Object.entries(DISPUTE_LABEL).map(([value, label]) => (
                <option key={value} value={`D:${value}`}>
                  {label}
                </option>
              ))}
            </optgroup>
          </select>
          <select
            className="select"
            aria-label="Owner"
            value={mine ? 'me' : 'all'}
            onChange={(e) => setMine(e.target.value === 'me')}
          >
            <option value="all">All owners</option>
            <option value="me">Owner: me</option>
          </select>
          <select className="select" aria-label="Age" value={age} onChange={(e) => setAge(e.target.value as typeof age)}>
            <option value="ANY">Any age</option>
            <option value="NEAR">Due in 1 day, or late</option>
            <option value="LATE">Late</option>
          </select>
        </div>
      </div>

      <div className="card">
        {loading ? (
          <div className="card-body muted">Loading…</div>
        ) : shown.length === 0 ? (
          <div className="card-body muted">{done ? 'Nothing is closed yet.' : 'Nothing needs your attention.'}</div>
        ) : (
          <div className="table-wrap">
            <table className="queue-table">
              <thead>
                <tr>
                  <th>Case</th>
                  <th>Reason</th>
                  <th>Age</th>
                  <th>Owner</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {shown.map((r) => (
                  <tr key={r.id}>
                    <td data-label="Case">
                      <Link to={`/cases/${r.case_id}`}>
                        {r.borrower_name ?? 'Borrower'} · XXXX{r.loan_account_last4}
                      </Link>
                    </td>
                    <td data-label="Reason">
                      <div>
                        <div>{r.kind === 'ESCALATION' ? CAUSE_LABEL[r.cause] : `Dispute: ${DISPUTE_LABEL[r.type]}`}</div>
                        <div className="cell-sub">
                          {r.kind === 'ESCALATION' ? r.next_action : (r.resolution_note ?? r.note)}
                        </div>
                      </div>
                    </td>
                    <td data-label="Age" className="num">
                      <span title={`Due ${formatIstDateTime(r.due_at)}`} className={isNear(r) ? 'badge b-warn' : ''}>
                        {isNear(r) && <AlertTriangle size={12} aria-label={r.overdue ? 'Late' : 'Due in 1 day'} />}
                        {Math.max(0, Math.floor((now - Date.parse(r.created_at)) / DAY))} d
                      </span>
                    </td>
                    <td data-label="Owner">
                      {r.owner.name} {r.level}
                    </td>
                    <td data-label="Action">
                      {isDone(r) ? (
                        <span className="badge b-neutral">
                          {r.state === 'CLOSED'
                            ? 'Closed'
                            : r.state === 'RESOLVED_FOR_BORROWER'
                              ? 'For the borrower'
                              : 'For the lender'}
                        </span>
                      ) : r.owner.id !== me?.user.id ? (
                        <span className="muted">Owner only</span>
                      ) : (
                        <div className="btn-row">
                          {r.kind === 'ESCALATION' && r.cause === 'FLAGGED_VISIT' && me.permissions.includes('O69') && (
                            <Link className="btn sm" to="/visits">
                              Review visit
                            </Link>
                          )}
                          <button type="button" className="btn sm" onClick={() => setDialog(r)}>
                            {r.kind === 'DISPUTE' ? 'Resolve…' : r.state === 'OPEN' ? 'Next action…' : 'Close…'}
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {(cursors.escalations || cursors.disputes) && (
        <div style={{ marginTop: 16 }}>
          <button type="button" className="btn" onClick={() => void load(cursors)}>
            Load more
          </button>
        </div>
      )}

      {dialog?.kind === 'DISPUTE' && (
        <ResolveModal dispute={dialog} onDone={() => void load()} onClose={() => setDialog(null)} />
      )}
      {dialog?.kind === 'ESCALATION' && (
        <EscalationModal escalation={dialog} onDone={() => void load()} onClose={() => setDialog(null)} />
      )}
    </div>
  )
}

/** O15 for an open escalation, then O72 to close it. */
function EscalationModal({
  escalation,
  onDone,
  onClose,
}: {
  escalation: EscalationItem
  onDone: () => void
  onClose: () => void
}) {
  const [text, setText] = useState('')
  const acting = escalation.state === 'OPEN'
  return (
    <FormModal
      title={acting ? 'Record next action' : 'Close escalation'}
      action={acting ? 'Save next action' : 'Close escalation'}
      disabled={acting && !text.trim()}
      onDone={onDone}
      onClose={onClose}
      onSubmit={() =>
        acting ? actOnEscalation(escalation.id, text.trim()) : closeEscalation(escalation.id, text.trim())
      }
    >
      <p className="muted">
        {CAUSE_LABEL[escalation.cause]}. {escalation.next_action}
      </p>
      <label>
        {acting ? 'Next action' : 'Note (optional)'}
        <input
          required={acting}
          maxLength={1000}
          list={acting ? 'next-actions' : undefined}
          value={text}
          onChange={(e) => setText(e.target.value)}
          autoFocus
        />
      </label>
      {acting && (
        <datalist id="next-actions">
          {SUGGESTED.map((s) => (
            <option key={s} value={s} />
          ))}
        </datalist>
      )}
    </FormModal>
  )
}

function ResolveModal({
  dispute,
  onDone,
  onClose,
}: {
  dispute: DisputeItem
  onDone: () => void
  onClose: () => void
}) {
  const [outcome, setOutcome] = useState<DisputeOutcome | ''>('')
  const [note, setNote] = useState('')
  return (
    <FormModal
      title="Resolve dispute"
      action="Resolve"
      disabled={!outcome || !note.trim()}
      onDone={onDone}
      onClose={onClose}
      onSubmit={() => resolveDispute(dispute.id, { outcome: outcome as DisputeOutcome, resolution_note: note.trim() })}
    >
      <p className="muted">
        {DISPUTE_LABEL[dispute.type]}
        {dispute.note ? `: ${dispute.note}` : ''}. Raised by {dispute.raised_by.name}.
      </p>
      <label>
        Outcome
        <select
          required
          className="select"
          value={outcome}
          onChange={(e) => setOutcome(e.target.value as DisputeOutcome)}
        >
          <option value="" disabled>
            Select the outcome
          </option>
          <option value="RESOLVED_FOR_BORROWER">For the borrower</option>
          <option value="RESOLVED_FOR_LENDER">For the lender</option>
        </select>
      </label>
      <label>
        Resolution note
        <input required maxLength={1000} value={note} onChange={(e) => setNote(e.target.value)} />
      </label>
    </FormModal>
  )
}

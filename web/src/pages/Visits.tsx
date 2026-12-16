import { FormEvent, useCallback, useEffect, useState } from 'react'
import { Link, useOutletContext } from 'react-router-dom'
import { Check, MessageSquareWarning } from 'lucide-react'
import {
  getOrgUnits,
  listAgents,
  listVisits,
  reviewVisit,
  type AgentLoad,
  type Me,
  type VisitItem,
  type VisitReviewState,
} from '../api'
import VisitPinMap from '../components/VisitPinMap'
import { formatErrorMessage, formatIstDateTime } from '../lib/format'

type ReviewFilter = 'FLAGGED' | 'ACCEPTED' | 'QUERIED' | 'ALL'

const FLAG_LABEL: Record<string, string> = {
  FAR: 'Far from address',
  MOCK_LOCATION: 'Mock location',
  CLOCK_MISMATCH: 'Clock mismatch',
  NO_FIX: 'No GPS fix',
}

function formatSyncDelay(seconds: number): string {
  if (seconds < 60) return `${seconds} s`
  if (seconds < 3600) return `${Math.round(seconds / 60)} min`
  return `${(seconds / 3600).toFixed(1)} h`
}

function reviewBadgeClass(state: VisitReviewState): string {
  if (state === 'ACCEPTED') return 'badge b-ok'
  if (state === 'QUERIED' || state === 'FLAGGED') return 'badge b-bad'
  return 'badge b-neutral'
}

/** W09 Visit review (`Wireframes.md` line 480; `R06-BR9`, `O69`, `O70`): branch L2 review queue. */
export default function Visits() {
  const me = useOutletContext<Me | undefined>()
  const [reviewState, setReviewState] = useState<ReviewFilter>('FLAGGED')
  const [agentId, setAgentId] = useState('')
  const [fromDay, setFromDay] = useState('')
  const [toDay, setToDay] = useState('')
  const [agents, setAgents] = useState<AgentLoad[]>([])
  const [items, setItems] = useState<VisitItem[]>([])
  const [nextCursor, setNextCursor] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const [reviewing, setReviewing] = useState<{ visit: VisitItem; action: 'ACCEPTED' | 'QUERIED' } | null>(null)
  const [note, setNote] = useState('')
  const [reviewError, setReviewError] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    if (!me?.permissions.includes('O42') || !me.permissions.includes('O13')) return
    getOrgUnits()
      .then((tree) => {
        const branchId = tree.regions.flatMap((r) => r.branches)[0]?.id
        if (branchId) return listAgents(branchId).then(setAgents)
      })
      .catch(() => undefined)
  }, [me])

  const load = useCallback(
    async (cursor?: string) => {
      setError('')
      if (!cursor) setLoading(true)
      try {
        const res = await listVisits({
          review_state: reviewState,
          agent_id: agentId || undefined,
          from: fromDay || undefined,
          to: toDay || undefined,
          limit: 25,
          cursor,
        })
        setItems((prev) => (cursor ? [...prev, ...res.items] : res.items))
        setNextCursor(res.next_cursor)
      } catch (err) {
        setError(formatErrorMessage(err, 'Could not load visits.'))
      } finally {
        setLoading(false)
      }
    },
    [reviewState, agentId, fromDay, toDay],
  )

  useEffect(() => {
    void load()
  }, [load])

  async function submitReview(e: FormEvent) {
    e.preventDefault()
    if (!reviewing) return
    setReviewError('')
    const trimmed = note.trim()
    if (!trimmed) {
      setReviewError('Enter a note before saving the review.')
      return
    }
    setSaving(true)
    try {
      const updated = await reviewVisit(reviewing.visit.id, { result: reviewing.action, note: trimmed })
      setNotice(`Visit marked ${updated.review_state}.`)
      setReviewing(null)
      setNote('')
      await load()
    } catch (err) {
      setReviewError(formatErrorMessage(err, 'Could not save visit review.'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Visit review</h1>
          <p>Check-in authenticity flags in your branch: pin vs pin-code centroid, accuracy, and capture delay.</p>
        </div>
      </div>

      {notice && (
        <div className="callout ok" role="status">
          <div>{notice}</div>
        </div>
      )}
      {error && (
        <div className="callout bad" role="alert">
          <div>{error}</div>
        </div>
      )}

      <div className="card import-card">
        <div className="toolbar">
          <div className="seg" role="group" aria-label="Review status filter">
            {(
              [
                ['FLAGGED', 'Flagged'],
                ['ACCEPTED', 'Accepted'],
                ['QUERIED', 'Queried'],
                ['ALL', 'All'],
              ] as const
            ).map(([value, label]) => (
              <button
                key={value}
                type="button"
                className={reviewState === value ? 'on' : ''}
                onClick={() => setReviewState(value)}
              >
                {label}
              </button>
            ))}
          </div>

          <select
            className="select"
            aria-label="Filter by agent"
            value={agentId}
            onChange={(e) => setAgentId(e.target.value)}
          >
            <option value="">All agents</option>
            {agents.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name}
              </option>
            ))}
          </select>

          <label className="muted" style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12.5 }}>
            From
            <input
              type="date"
              className="select"
              value={fromDay}
              onChange={(e) => setFromDay(e.target.value)}
            />
          </label>
          <label className="muted" style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12.5 }}>
            To
            <input
              type="date"
              className="select"
              value={toDay}
              onChange={(e) => setToDay(e.target.value)}
            />
          </label>
        </div>
      </div>

      {loading ? (
        <div className="card">
          <div className="card-body muted">Loading visits...</div>
        </div>
      ) : items.length === 0 ? (
        <div className="card">
          <div className="card-body muted">
            {reviewState === 'FLAGGED' ? 'No flagged visits' : 'No visits match these filters.'}
          </div>
        </div>
      ) : (
        <div className="grid g-1-1">
          {items.map((v) => {
            const isFlagged = v.flags.length > 0
            return (
              <section key={v.id} className="card">
                <div className="card-head" style={{ alignItems: 'flex-start', gap: 12 }}>
                  <div>
                    <h3 style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
                      <Link to={`/cases/${v.case_id}`} style={{ textDecoration: 'underline', textUnderlineOffset: 3 }}>
                        {v.borrower.name ?? 'Borrower'} · XXXX{v.loan_account_last4}
                      </Link>
                      <span className={reviewBadgeClass(v.review_state)}>{v.review_state}</span>
                    </h3>
                    <div className="sub">
                      Agent: {v.agent.name} · Pin {v.borrower.pincode}
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', justifyContent: 'flex-end' }}>
                    {v.flags.map((f) => (
                      <span key={f} className="badge b-warn">
                        {FLAG_LABEL[f] ?? f}
                      </span>
                    ))}
                    {v.sync_result === 'FLAGGED_VIOLATION' && (
                      <span className="badge b-bad">
                        Guard: {v.rule_ids.join(', ')}
                      </span>
                    )}
                  </div>
                </div>

                <div className="card-body stack" style={{ gap: 12 }}>
                  <VisitPinMap
                    lat={v.lat}
                    lng={v.lng}
                    accuracyM={v.accuracy_m}
                    centroid={v.centroid}
                    pincode={v.borrower.pincode}
                    flagged={isFlagged}
                  />

                  <dl className="kv">
                    <dt>Captured</dt>
                    <dd className="num">
                      {formatIstDateTime(v.gps_time ?? v.device_time, 'medium')} IST ({v.gps_time ? 'GPS' : 'Device clock'})
                    </dd>
                    <dt>Received</dt>
                    <dd className="num">
                      {formatIstDateTime(v.received_at, 'medium')} IST · Sync delay {formatSyncDelay(v.sync_delay_s)}
                    </dd>
                    <dt>Distance</dt>
                    <dd className="num">
                      {v.distance_m !== null ? `${(v.distance_m / 1000).toFixed(2)} km from pin centre` : 'No fix'}
                    </dd>
                    <dt>Accuracy &amp; source</dt>
                    <dd>
                      {v.accuracy_band}
                      {v.accuracy_m !== null ? ` (±${Math.round(v.accuracy_m)} m)` : ''} · {v.fix_source}
                      {v.mocked ? ' · Mock provider' : ''}
                    </dd>
                    <dt>Outcome</dt>
                    <dd>
                      {v.outcome
                        ? `${v.outcome.who_reached}${v.outcome.result ? ` · ${v.outcome.result}` : ''}`
                        : 'Not logged yet'}
                    </dd>
                    {v.review_note && (
                      <>
                        <dt>Review note</dt>
                        <dd>
                          {v.review_note}
                          {v.reviewed_by_name ? ` — ${v.reviewed_by_name}` : ''}
                        </dd>
                      </>
                    )}
                  </dl>

                  {v.review_state === 'FLAGGED' && (
                    <div className="btn-row">
                      <button
                        type="button"
                        className="btn primary sm"
                        onClick={() => {
                          setReviewError('')
                          setNote('')
                          setReviewing({ visit: v, action: 'ACCEPTED' })
                        }}
                      >
                        <Check size={14} />
                        Accept
                      </button>
                      <button
                        type="button"
                        className="btn sm"
                        onClick={() => {
                          setReviewError('')
                          setNote('')
                          setReviewing({ visit: v, action: 'QUERIED' })
                        }}
                      >
                        <MessageSquareWarning size={14} />
                        Query…
                      </button>
                    </div>
                  )}
                </div>
              </section>
            )
          })}
        </div>
      )}

      {nextCursor && (
        <div style={{ marginTop: 16 }}>
          <button type="button" className="btn" onClick={() => void load(nextCursor)}>
            Load more visits
          </button>
        </div>
      )}

      {reviewing && (
        <div className="modal-backdrop" role="presentation" onClick={() => !saving && setReviewing(null)}>
          <form
            className="card modal"
            style={{ padding: 20 }}
            onClick={(e) => e.stopPropagation()}
            onSubmit={submitReview}
          >
            <h3>
              {reviewing.action === 'ACCEPTED' ? 'Accept flagged visit' : 'Query flagged visit'}
            </h3>
            <p className="muted">
              {reviewing.visit.borrower.name ?? 'Borrower'} · XXXX{reviewing.visit.loan_account_last4} ·{' '}
              {reviewing.visit.flags.join(', ')}
            </p>
            <label>
              Note (required)
              <input
                type="text"
                className="select"
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder={
                  reviewing.action === 'ACCEPTED'
                    ? 'Reason this check-in is valid'
                    : 'Question or discrepancy for follow-up'
                }
                autoFocus
                required
              />
            </label>
            {reviewError && (
              <div className="callout bad" role="alert" style={{ marginBottom: 0 }}>
                <div>{reviewError}</div>
              </div>
            )}
            <div className="btn-row" style={{ justifyContent: 'flex-end' }}>
              <button type="button" className="btn sm" disabled={saving} onClick={() => setReviewing(null)}>
                Cancel
              </button>
              <button
                type="submit"
                className={`btn sm ${reviewing.action === 'ACCEPTED' ? 'primary' : 'danger'}`}
                disabled={saving}
              >
                {saving ? 'Saving…' : reviewing.action === 'ACCEPTED' ? 'Confirm Accept' : 'Send Query'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}

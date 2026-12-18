import { FormEvent, Fragment, useCallback, useEffect, useRef, useState } from 'react'
import { Link, useOutletContext, useParams } from 'react-router-dom'
import { CalendarCheck, Download, Eye, EyeOff, Link2, MessageCircleWarning, Radio, Send, ShieldAlert, ShieldX, XCircle } from 'lucide-react'
import {
  CAUSE_LABEL,
  DISPUTE_LABEL,
  clearCaseTrackOverride,
  closeCase,
  downloadEvidencePack,
  fetchRecordingAudioUrl,
  getCaseDetail,
  overrideCaseTrack,
  sendNudge,
  subscribeCaseEvents,
  unmaskCaseField,
  type CaseDetail as CaseDetailType,
  type CaseStatus,
  type DisputeType,
  type EscalationCause,
  type Me,
  type ScoreLanguage,
  type UnmaskField,
} from '../api'
import { CancelPromiseModal, DisputeModal, PromiseModal } from '../components/cases/FollowUpModals'
import {
  CloseCaseModal,
  PaymentLinkModal,
  TrackOverrideModal,
  UnmaskModal,
  type TrackOverrideDraft,
} from '../components/cases/CaseModals'
import {
  BucketBadge,
  DefaultFlagBadge,
  ScoreBadge,
  StatusBadge,
  TrackBadge,
} from '../components/ui'
import { ApiError } from '../api'
import { NoteDetail } from '../components/cases/NoteDetail'
import { formatErrorMessage, formatInrFromPaise, formatIstDateTime } from '../lib/format'

const SENTIMENT_LABEL: Record<string, string> = { NEGATIVE: 'Negative', NEUTRAL: 'Neutral', POSITIVE: 'Positive' }

export default function CaseDetail() {
  const { id } = useParams<{ id: string }>()
  const me = useOutletContext<Me | undefined>()
  const [detail, setDetail] = useState<CaseDetailType | null>(null)
  const [language, setLanguage] = useState<ScoreLanguage>('en')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [liveConnected, setLiveConnected] = useState(false)
  const [statusFlash, setStatusFlash] = useState(false)
  const prevStatusRef = useRef<CaseStatus | null>(null)

  const [timelineFilter, setTimelineFilter] = useState<string>('ALL')
  const [unmasked, setUnmasked] = useState<Partial<Record<UnmaskField, string>>>({})
  const [unmaskModal, setUnmaskModal] = useState<UnmaskField | null>(null)
  const [unmaskReason, setUnmaskReason] = useState('')
  const [unmaskError, setUnmaskError] = useState('')
  const [unmaskBusy, setUnmaskBusy] = useState(false)

  const [packBusy, setPackBusy] = useState(false)
  const [linkModal, setLinkModal] = useState(false)
  const [followUpModal, setFollowUpModal] = useState<'PROMISE' | 'CANCEL' | 'DISPUTE' | null>(null)
  const [closeModal, setCloseModal] = useState(false)
  const [closeReasonCode, setCloseReasonCode] = useState<'SETTLED' | 'WRITTEN_OFF'>('SETTLED')
  const [closeNote, setCloseNote] = useState('')
  const [closeError, setCloseError] = useState('')
  const [closeBusy, setCloseBusy] = useState(false)

  const [overrideModal, setOverrideModal] = useState(false)
  const [overrideDraft, setOverrideDraft] = useState<TrackOverrideDraft>({
    track: 'DIGITAL',
    reasonCode: 'HARDSHIP',
    reasonText: '',
  })
  const [overrideError, setOverrideError] = useState('')
  const [overrideBusy, setOverrideBusy] = useState(false)
  const [pinClearError, setPinClearError] = useState('')
  const [nudge, setNudge] = useState<{ ok: boolean; text: string }>()
  const [nudgeBusy, setNudgeBusy] = useState(false)
  const [audioUrls, setAudioUrls] = useState<Record<string, string>>({})
  const [audioError, setAudioError] = useState('')

  const load = useCallback(
    async (silent = false) => {
      if (!id) return
      if (!silent) setLoading(true)
      setError('')
      try {
        const next = await getCaseDetail(id, language)
        if (prevStatusRef.current && prevStatusRef.current !== next.status) {
          setStatusFlash(true)
        }
        prevStatusRef.current = next.status
        setDetail(next)
      } catch (err) {
        setError(formatErrorMessage(err, 'Could not load case details.'))
      } finally {
        setLoading(false)
      }
    },
    [id, language],
  )

  useEffect(() => {
    void load(false)
  }, [load])

  useEffect(() => {
    if (!statusFlash) return
    const timer = window.setTimeout(() => setStatusFlash(false), 1100)
    return () => window.clearTimeout(timer)
  }, [statusFlash])

  useEffect(() => {
    if (!id) return
    return subscribeCaseEvents(
      id,
      () => {
        void load(true)
      },
      setLiveConnected,
    )
  }, [id, load])

  async function submitUnmask(e: FormEvent) {
    e.preventDefault()
    if (!id || !unmaskModal) return
    setUnmaskError('')
    setUnmaskBusy(true)
    try {
      const res = await unmaskCaseField(id, unmaskModal, unmaskReason.trim())
      setUnmasked((prev) => ({ ...prev, [unmaskModal]: res.value ?? '—' }))
      setUnmaskModal(null)
      setUnmaskReason('')
    } catch (err) {
      setUnmaskError(formatErrorMessage(err, 'Could not unmask field.'))
    } finally {
      setUnmaskBusy(false)
    }
  }

  async function submitClose(e: FormEvent) {
    e.preventDefault()
    if (!id || !detail) return
    setCloseError('')
    setCloseBusy(true)
    try {
      await closeCase(id, {
        version: detail.version,
        close_reason: closeReasonCode,
        reason: closeNote.trim(),
      })
      setCloseModal(false)
      setCloseNote('')
      await load(true)
    } catch (err) {
      setCloseError(formatErrorMessage(err, 'Could not close case.'))
      await load(true)
    } finally {
      setCloseBusy(false)
    }
  }

  async function submitOverride(e: FormEvent) {
    e.preventDefault()
    if (!id || !detail) return
    setOverrideError('')
    setOverrideBusy(true)
    try {
      const updated = await overrideCaseTrack(
        id,
        {
          version: detail.version,
          track: overrideDraft.track,
          reason_code: overrideDraft.reasonCode,
          reason_text: overrideDraft.reasonText.trim() || undefined,
        },
        language,
      )
      setDetail(updated)
      setOverrideModal(false)
      setOverrideDraft((prev) => ({ ...prev, reasonText: '' }))
      setPinClearError('')
    } catch (err) {
      setOverrideError(formatErrorMessage(err, 'Could not override track.'))
      await load(true)
    } finally {
      setOverrideBusy(false)
    }
  }

  async function handleClearPin() {
    if (!id || !detail) return
    setPinClearError('')
    setOverrideBusy(true)
    try {
      const updated = await clearCaseTrackOverride(id, detail.version, language)
      setDetail(updated)
    } catch (err) {
      setPinClearError(formatErrorMessage(err, 'Could not clear track pin.'))
      await load(true)
    } finally {
      setOverrideBusy(false)
    }
  }

  async function exportPack(format: 'pdf' | 'json') {
    if (!id) return
    setNudge(undefined)
    setPackBusy(true)
    try {
      await downloadEvidencePack(id, format)
      setNudge({ ok: true, text: 'The evidence pack is downloaded. The audit log has this export.' })
    } catch (err) {
      setNudge({ ok: false, text: formatErrorMessage(err) })
    } finally {
      setPackBusy(false)
    }
  }

  // O6 (R08-BR8, R15-BR5): a blocked reminder shows its rule IDs and stays on the timeline.
  async function sendReminder() {
    if (!id) return
    setNudge(undefined)
    setNudgeBusy(true)
    try {
      const sent = await sendNudge(id, 'REMINDER')
      const what =
        sent.status === 'SIMULATED'
          ? 'SIMULATED. See the demo inbox; nothing was sent.'
          : sent.status === 'UNKNOWN'
            ? 'no answer yet. The timeline shows the result.'
            : `${sent.status}.`
      setNudge({ ok: true, text: `Reminder by ${sent.channel}: ${what}` })
    } catch (err) {
      // The server's message, not the attempt ID that a blocked nudge puts in `errors`.
      const reason = err instanceof Error ? err.message : 'Could not send the reminder.'
      const rules = err instanceof ApiError ? err.ruleIds : []
      // Design System §5: Blocked: {reason}. Rule {ID}. {What to do next}.
      const next = rules.includes('CR-01')
        ? 'Send it inside the contact window.'
        : rules.includes('CR-06')
          ? 'Send it when the cap allows.'
          : 'Clear the cause, then send it again.'
      setNudge({ ok: false, text: rules.length ? `Blocked: ${reason} Rule ${rules.join(', ')}. ${next}` : reason })
    } finally {
      setNudgeBusy(false)
      await load(true)
    }
  }

  if (loading && !detail) {
    return (
      <div className="page">
        <div className="crumb">
          <Link to="/queue">Case queue</Link>
        </div>
        <div className="card card-body muted">Loading case…</div>
      </div>
    )
  }

  if (error && !detail) {
    return (
      <div className="page">
        <div className="crumb">
          <Link to="/queue">Case queue</Link>
        </div>
        <div className="callout bad" role="alert">
          <div>{error}</div>
        </div>
      </div>
    )
  }

  if (!detail) return null

  const canUnmask = !!me?.permissions.includes('O9')
  const isOpen = detail.status !== 'PAID' && detail.status !== 'CLOSED'
  const canMakeLink = !!me?.permissions.includes('O7') && isOpen
  const canPromise = !!me?.permissions.includes('O52') && isOpen
  const canDispute = !!me?.permissions.includes('O54') && isOpen
  const canCancelPromise = !!me?.permissions.includes('O53') && isOpen && !!detail.open_promise
  const canClose = !!me?.permissions.includes('O51') && isOpen
  const canOverrideTrack = !!me?.permissions.includes('O5') && isOpen
  const canClearTrack = !!me?.permissions.includes('O50') && isOpen && !!detail.track_pinned_until
  const canPlayRecording = !!me?.permissions.includes('O56')
  const timelineItems =
    timelineFilter === 'ALL'
      ? detail.timeline
      : detail.timeline.filter((item) => item.kind === timelineFilter)

  const unmaskRows: { field: UnmaskField; label: string; masked: string | null }[] = [
    { field: 'PHONE', label: 'Phone', masked: detail.borrower.phone },
    { field: 'EMAIL', label: 'Email', masked: detail.borrower.email },
    {
      field: 'LOAN_ACCOUNT_NO',
      label: 'Loan account',
      masked: detail.borrower.loan_account_no ?? `XXXX${detail.loan_account_last4}`,
    },
  ]

  return (
    <div className="page">
      <div className="crumb">
        <Link to="/queue">Case queue</Link> / <span className="mono">{detail.id.slice(0, 8)}</span>
      </div>

      <div className="page-head">
        <div>
          <h1 style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            <span>{detail.borrower.name ?? '—'}</span>
            <StatusBadge s={detail.status} flash={statusFlash} />
            {detail.default_flag && <DefaultFlagBadge />}
            {detail.is_synthetic && <span className="demo-tag">Synthetic data</span>}
          </h1>
          <p className="mono">
            Loan {detail.borrower.loan_account_no ?? `••••${detail.loan_account_last4}`} · {detail.portfolio.name} ·{' '}
            {detail.branch?.name ?? `Unmapped (${detail.borrower.pincode})`} · v{detail.version}
          </p>
        </div>
        <div className="btn-row" style={{ alignItems: 'center' }}>
          <span className={`badge ${liveConnected ? 'b-ok' : 'b-neutral'}`} title="Live case stream">
            <Radio size={12} />
            {liveConnected ? 'Live' : 'Connecting'}
          </span>
          <select
            className="select"
            aria-label="Reason language"
            value={language}
            onChange={(e) => setLanguage(e.target.value as ScoreLanguage)}
          >
            <option value="en">English</option>
            <option value="hi">हिन्दी</option>
            <option value="mr">मराठी</option>
          </select>
          {me?.permissions.includes('O6') && (
            <button className="btn" disabled={nudgeBusy} onClick={() => void sendReminder()}>
              <Send size={15} />
              Send reminder
            </button>
          )}
          {canMakeLink && (
            <button className="btn" onClick={() => setLinkModal(true)}>
              <Link2 size={15} />
              Payment link…
            </button>
          )}
          {canPromise && (
            <button className="btn" onClick={() => setFollowUpModal('PROMISE')}>
              <CalendarCheck size={15} />
              Record promise…
            </button>
          )}
          {canDispute && (
            <button className="btn" onClick={() => setFollowUpModal('DISPUTE')}>
              <MessageCircleWarning size={15} />
              Raise dispute…
            </button>
          )}
          {me?.permissions.includes('O8') &&
            (['pdf', 'json'] as const).map((format) => (
              <button key={format} className="btn" disabled={packBusy} onClick={() => void exportPack(format)}>
                <Download size={15} />
                Evidence pack ({format.toUpperCase()})
              </button>
            ))}
          {canClose && (
            <button
              className="btn"
              onClick={() => {
                setCloseError('')
                setCloseModal(true)
              }}
            >
              <XCircle size={15} />
              Close case…
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="callout bad" role="alert" style={{ marginBottom: 16 }}>
          <div>{error}</div>
        </div>
      )}

      {nudge && (
        <div className={`callout ${nudge.ok ? 'ok' : 'bad'}`} role={nudge.ok ? 'status' : 'alert'} style={{ marginBottom: 16 }}>
          {!nudge.ok && <ShieldX size={17} style={{ flex: 'none' }} />}
          <div>{nudge.text}</div>
        </div>
      )}

      {isOpen && detail.open_disputes.length > 0 && (
        <div className="callout" role="status" style={{ marginBottom: 16 }}>
          <ShieldAlert size={17} style={{ flex: 'none' }} />
          <div>
            <b>Dispute open:</b> {detail.open_disputes.map((d) => DISPUTE_LABEL[d.type as DisputeType]).join(', ')}.
            Reminders are stopped (CR-07).
            {detail.open_disputes.some((d) => d.type === 'AGENT_CONDUCT') &&
              ' The agent of this case may not contact the borrower.'}
          </div>
        </div>
      )}

      {detail.open_escalations.length > 0 && (
        <div className="callout" role="status" style={{ marginBottom: 16 }}>
          <ShieldAlert size={17} style={{ flex: 'none' }} />
          <div>
            {detail.open_escalations.map((x) => (
              <div key={x.id}>
                <b>Escalated to {x.level}:</b> {CAUSE_LABEL[x.cause as EscalationCause]}. {x.next_action}
              </div>
            ))}
            {me?.permissions.includes('O14') && <Link to="/escalations">Open the list</Link>}
          </div>
        </div>
      )}

      {detail.excess_amount > 0 && (
        <div className="callout" role="status" style={{ marginBottom: 16 }}>
          <ShieldAlert size={17} style={{ flex: 'none' }} />
          <div>
            <b>Paid {formatInrFromPaise(detail.excess_amount)} too much.</b> Refund it in the lender&apos;s books. RecoverIQ
            does not make refunds.
          </div>
        </div>
      )}
      {detail.state_warning && (
        <div className="callout" role="status" style={{ marginBottom: 16 }}>
          <ShieldAlert size={17} style={{ flex: 'none' }} />
          <div>
            <b>{detail.state_warning.rule_id}:</b> {detail.state_warning.message}
          </div>
        </div>
      )}

      <div className="grid g-3-summary" style={{ marginBottom: 16 }}>
        <div className="card">
          <div className="card-head">
            <h3>Score</h3>
            {detail.score && (
              <span className="sub">{detail.score.source === 'AI' ? 'AI model' : 'Scored by rules'}</span>
            )}
          </div>
          <div className="card-body">
            {detail.score ? (
              <>
                <div style={{ marginBottom: 12 }}>
                  <ScoreBadge
                    value={detail.score.value}
                    band={detail.score.band}
                    source={detail.score.source}
                    modelVersion={detail.score.model_version}
                  />
                </div>
                {detail.score.reasons.length > 0 ? (
                  <ol style={{ margin: 0, paddingLeft: 18, display: 'flex', flexDirection: 'column', gap: 6 }}>
                    {detail.score.reasons.map((r) => (
                      <li key={r.code}>{r.text}</li>
                    ))}
                  </ol>
                ) : (
                  <p className="muted" style={{ margin: 0 }}>
                    No risk factors contributing points.
                  </p>
                )}
                <div className="cell-sub" style={{ marginTop: 10 }}>
                  Location and identity fields are never inputs (R02-BR3).
                </div>
              </>
            ) : (
              <p className="muted" style={{ margin: 0 }}>
                Not yet scored.
              </p>
            )}
          </div>
        </div>

        <div className="card">
          <div className="card-head">
            <h3>Money</h3>
            <BucketBadge b={detail.asset_tag} />
          </div>
          <div className="card-body">
            <div className="num" style={{ fontSize: 26, fontWeight: 600, marginBottom: 10 }}>
              {formatInrFromPaise(detail.overdue_amount)}
            </div>
            <dl className="kv">
              <dt>Principal</dt>
              <dd className="num">{formatInrFromPaise(detail.overdue_principal)}</dd>
              <dt>Interest</dt>
              <dd className="num">{formatInrFromPaise(detail.overdue_interest)}</dd>
              <dt>Penal</dt>
              <dd className="num">
                {formatInrFromPaise(detail.penal_charges)}
                {detail.penal_reason ? ` (${detail.penal_reason})` : ''}
              </dd>
              {detail.pending_amount > 0 && (
                <>
                  <dt>Pending cash</dt>
                  <dd className="num">{formatInrFromPaise(detail.pending_amount)}</dd>
                </>
              )}
              {detail.payment_link && (
                <>
                  <dt>Payment pending</dt>
                  <dd className="num">{formatInrFromPaise(detail.payment_link.amount)} by link</dd>
                </>
              )}
              <dt>Days past due</dt>
              <dd className="num">{detail.dpd} days</dd>
              <dt>EMI</dt>
              <dd className="num">{formatInrFromPaise(detail.emi_amount)}</dd>
            </dl>
          </div>
        </div>

        <div className="card">
          <div className="card-head">
            <h3>Assignment</h3>
            <TrackBadge track={detail.track} />
          </div>
          <div className="card-body">
            <dl className="kv">
              <dt>Branch</dt>
              <dd>{detail.branch?.name ?? 'Unmapped pin code'}</dd>
              <dt>Agent</dt>
              <dd>{detail.allocation?.agent_name ?? 'Unassigned'}</dd>
              {detail.allocation && (
                <>
                  <dt>Visitable from</dt>
                  <dd className="mono">
                    {detail.allocation.visitable_from
                      ? formatIstDateTime(detail.allocation.visitable_from)
                      : detail.allocation.notice_channel === 'POST'
                        ? 'Awaiting postal notice date'
                        : 'Pending'}
                  </dd>
                </>
              )}
              <dt>Pinned</dt>
              <dd>
                {detail.track_pinned_until ? (
                  <div>
                    <div>
                      Pinned by {detail.track_pinned_by ?? 'manager'} until{' '}
                      {formatIstDateTime(detail.track_pinned_until)}
                    </div>
                    {detail.track_pin_reason && (
                      <div className="cell-sub">
                        {detail.track_pin_reason}
                        {detail.track_pin_text ? ` — ${detail.track_pin_text}` : ''}
                      </div>
                    )}
                  </div>
                ) : (
                  'Not pinned'
                )}
              </dd>
              <dt>Open promise</dt>
              <dd>
                {detail.open_promise
                  ? `${formatInrFromPaise(detail.open_promise.amount)} due ${detail.open_promise.due_date}`
                  : 'None'}
                {canCancelPromise && (
                  <div style={{ marginTop: 4 }}>
                    <button type="button" className="btn sm" onClick={() => setFollowUpModal('CANCEL')}>
                      Cancel promise…
                    </button>
                  </div>
                )}
              </dd>
              <dt>Open disputes</dt>
              <dd className="num">{detail.open_disputes.length}</dd>
            </dl>
            {(canOverrideTrack || canClearTrack) && (
              <div className="btn-row" style={{ marginTop: 12 }}>
                {canOverrideTrack && (
                  <button
                    type="button"
                    className="btn sm"
                    onClick={() => {
                      setOverrideError('')
                      setOverrideDraft((prev) => ({
                        ...prev,
                        track: detail.track === 'FIELD' ? 'DIGITAL' : 'FIELD',
                      }))
                      setOverrideModal(true)
                    }}
                  >
                    Override…
                  </button>
                )}
                {canClearTrack && (
                  <button
                    type="button"
                    className="btn sm"
                    disabled={overrideBusy}
                    onClick={() => void handleClearPin()}
                  >
                    Clear pin
                  </button>
                )}
              </div>
            )}
            {pinClearError && (
              <div role="alert" style={{ color: 'var(--bad)', marginTop: 8, fontSize: 12 }}>
                {pinClearError}
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="grid g-2-1">
        <div className="card">
          <div className="card-head">
            <h3>Timeline</h3>
            <select
              className="select"
              aria-label="Timeline filter"
              value={timelineFilter}
              onChange={(e) => setTimelineFilter(e.target.value)}
            >
              <option value="ALL">All events</option>
              <option value="NUDGE">Messages</option>
              <option value="STATUS">Status</option>
              <option value="TRACK">Track</option>
              <option value="PAYMENT">Payments</option>
              <option value="PROMISE">Promises</option>
              <option value="DISPUTE">Disputes</option>
              <option value="ESCALATION">Escalations</option>
              <option value="CALL">Calls</option>
              <option value="VISIT">Visits</option>
              <option value="MFI_MEETING">MFI meetings</option>
              <option value="OUTCOME">Outcomes</option>
              <option value="NOTE">Notes</option>
            </select>
          </div>
          <div className="card-body">
            {audioError && (
              <div className="callout bad" role="alert" style={{ marginBottom: 12 }}>
                {audioError}
              </div>
            )}
            {timelineItems.length > 0 ? (
              <div className="tl">
                {timelineItems.map((item) => (
                  <div
                    key={item.id}
                    className={`tl-item ${item.kind === 'PAYMENT' ? 'ok' : item.kind === 'DISPUTE' || item.kind === 'ESCALATION' ? 'bad' : ''}`}
                  >
                    <div className="tl-time" style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                      <span>
                        {formatIstDateTime(item.at, 'medium')} · {item.actor}
                      </span>
                      {item.seq && <span className="mono">seq {item.seq}</span>}
                    </div>
                    <div className="tl-title">{item.summary}</div>
                    {item.flags && item.flags.length > 0 && (
                      <div className="tl-note mono">Flags: {item.flags.join(', ')}</div>
                    )}
                    {item.rule_ids && item.rule_ids.length > 0 && (
                      <div className="tl-note mono">Rules: {item.rule_ids.join(', ')}</div>
                    )}
                    {item.kind === 'NOTE' && (
                      <NoteDetail
                        item={item}
                        canPlay={!!me?.permissions.includes('O57')}
                        canSeeHistory={!!me?.permissions.includes('O58')}
                      />
                    )}
                    {item.recording_id && item.recording_state !== 'PURGED' && canPlayRecording && (
                      <div className="tl-note" style={{ marginTop: 6 }}>
                        {audioUrls[item.recording_id] ? (
                          <audio controls src={audioUrls[item.recording_id]} style={{ height: 32 }} />
                        ) : (
                          <button
                            type="button"
                            className="btn sm"
                            onClick={async () => {
                              setAudioError('')
                              try {
                                const url = await fetchRecordingAudioUrl(item.recording_id!)
                                setAudioUrls((prev) => ({ ...prev, [item.recording_id!]: url }))
                              } catch (err) {
                                setAudioError(err instanceof Error ? err.message : 'Could not load audio.')
                              }
                            }}
                          >
                            Play call recording (logged)
                          </button>
                        )}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <p className="muted" style={{ margin: 0 }}>
                No timeline events recorded yet.
              </p>
            )}
          </div>
        </div>

        <div className="stack">
          <div className="card">
            <div className="card-head">
              <h3>Borrower</h3>
              <span className="sub">{detail.preferred_language.toUpperCase()}</span>
            </div>
            <div className="card-body">
              <dl className="kv">
                {unmaskRows.map(({ field, label, masked }) => {
                  const revealed = unmasked[field]
                  return (
                    <Fragment key={field}>
                      <dt>{label}</dt>
                      <dd style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                        <span className="mono">{revealed ?? masked ?? '—'}</span>
                        {canUnmask && masked && (
                          <button
                            className="btn sm"
                            onClick={() => {
                              if (revealed) {
                                setUnmasked((prev) => ({ ...prev, [field]: undefined }))
                              } else {
                                setUnmaskError('')
                                setUnmaskModal(field)
                              }
                            }}
                          >
                            {revealed ? <EyeOff size={13} /> : <Eye size={13} />}
                            {revealed ? 'Hide' : 'Unmask…'}
                          </button>
                        )}
                      </dd>
                    </Fragment>
                  )
                })}

                <dt>Address</dt>
                <dd>{detail.borrower.address ?? detail.borrower.pincode}</dd>

                <dt>State</dt>
                <dd>
                  {detail.borrower.city ? `${detail.borrower.city}, ` : ''}
                  {detail.borrower.state} · {detail.borrower.pincode}
                </dd>

                {detail.borrower.sentiment_signals && (
                  <>
                    <dt>Sentiment</dt>
                    <dd>
                      {/* R19-BR4: the band and the reasons behind it, to choose the approach */}
                      <div>{SENTIMENT_LABEL[detail.borrower.sentiment_band ?? ''] ?? 'Not rated'}</div>
                      {detail.borrower.sentiment_signals.length > 0 && (
                        <ul className="sub" style={{ margin: '4px 0 0', paddingLeft: 16 }}>
                          {detail.borrower.sentiment_signals.map((s) => (
                            <li key={`${s.occurred_at}-${s.reason}`}>
                              {formatIstDateTime(s.occurred_at)} · {s.reason} ·{' '}
                              {s.value < 0 ? 'Negative' : s.value > 0 ? 'Positive' : 'Neutral'} ·{' '}
                              {s.label_by === 'AI' ? 'AI' : 'Rules'}
                            </li>
                          ))}
                        </ul>
                      )}
                    </dd>
                  </>
                )}
              </dl>
            </div>
          </div>

          <div className="card">
            <div className="card-head">
              <h3>Account history</h3>
              <span className="sub">As of {detail.as_of_date}</span>
            </div>
            <div className="card-body">
              <dl className="kv">
                <dt>Oldest due</dt>
                <dd className="num">{detail.oldest_unpaid_due_date}</dd>
                <dt>Missed EMIs</dt>
                <dd className="num">{detail.missed_emis ?? '—'}</dd>
                <dt>Bounces (6m)</dt>
                <dd className="num">{detail.bounce_count ?? '—'}</dd>
                {detail.close_reason && (
                  <>
                    <dt>Close reason</dt>
                    <dd>{detail.close_reason}</dd>
                  </>
                )}
              </dl>
            </div>
          </div>
        </div>
      </div>

      {unmaskModal && (
        <UnmaskModal
          field={unmaskModal}
          reason={unmaskReason}
          error={unmaskError}
          busy={unmaskBusy}
          onReasonChange={setUnmaskReason}
          onSubmit={submitUnmask}
          onClose={() => {
            setUnmaskModal(null)
            setUnmaskReason('')
          }}
        />
      )}

      {linkModal && canMakeLink && (
        <PaymentLinkModal
          caseId={detail.id}
          overdue={detail.overdue_amount}
          active={detail.payment_link}
          onCreated={() => void load(true)}
          onClose={() => setLinkModal(false)}
        />
      )}

      {followUpModal === 'PROMISE' && (
        <PromiseModal
          caseId={detail.id}
          version={detail.version}
          overdue={detail.overdue_amount}
          replaces={!!detail.open_promise}
          now={me?.lender?.simulated_now ? Date.parse(me.lender.simulated_now) : Date.now()}
          onDone={() => void load(true)}
          onClose={() => setFollowUpModal(null)}
        />
      )}
      {followUpModal === 'CANCEL' && detail.open_promise && (
        <CancelPromiseModal
          promiseId={detail.open_promise.id}
          version={detail.version}
          onDone={() => void load(true)}
          onClose={() => setFollowUpModal(null)}
        />
      )}
      {followUpModal === 'DISPUTE' && (
        <DisputeModal
          caseId={detail.id}
          version={detail.version}
          onDone={() => void load(true)}
          onClose={() => setFollowUpModal(null)}
        />
      )}

      {closeModal && (
        <CloseCaseModal
          closeReason={closeReasonCode}
          note={closeNote}
          error={closeError}
          busy={closeBusy}
          onCloseReasonChange={setCloseReasonCode}
          onNoteChange={setCloseNote}
          onSubmit={submitClose}
          onClose={() => setCloseModal(false)}
        />
      )}

      {overrideModal && (
        <TrackOverrideModal
          draft={overrideDraft}
          error={overrideError}
          busy={overrideBusy}
          onDraftChange={setOverrideDraft}
          onSubmit={submitOverride}
          onClose={() => setOverrideModal(false)}
        />
      )}
    </div>
  )
}

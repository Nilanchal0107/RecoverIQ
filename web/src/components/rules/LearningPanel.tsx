import { useCallback, useEffect, useState } from 'react'
import {
  decideLearningProposal,
  listLearningProposals,
  runLearningJob,
  type HoldoutCounts,
  type LearningProposal,
  type Me,
} from '../../api'
import { formatErrorMessage } from '../../lib/format'

const pct = (x: number | null | undefined) => (x == null ? '—' : `${Math.round(x * 100)} %`)

function Values({ params }: { params: Record<string, unknown> | null }) {
  if (!params) return <span className="muted">—</span>
  return (
    <dl className="kv">
      {Object.entries(params).map(([k, v]) => (
        <div key={k} style={{ display: 'contents' }}>
          <dt>{k}</dt>
          <dd className="num">
            {Array.isArray(v)
              ? (v as { min: number; max: number | null; points: number }[])
                  .map((t) => `${t.min}–${t.max ?? '+'}: ${t.points}`)
                  .join(' · ')
              : String(v)}
          </dd>
        </div>
      ))}
    </dl>
  )
}

function ProposalCard({
  p,
  me,
  busy,
  onDecide,
}: {
  p: LearningProposal
  me: Me | undefined
  busy: boolean
  onDecide: (decision: 'APPROVE' | 'REJECT', reason: string) => void
}) {
  const [reason, setReason] = useState('')
  const v = p.validation
  const mine = p.origin === 'HAND_DRAFT' && p.drafted_by === me?.user.id
  // R14-BR5: an L1 decides; the Executive only another person's hand draft; never one's own draft.
  const canDecide =
    p.state === 'PROPOSED' &&
    !mine &&
    (me?.role === 'L1' || (me?.role === 'EXEC' && p.origin === 'HAND_DRAFT'))
  return (
    <div className="card" style={{ marginTop: 12 }}>
      <div className="card-head">
        <h3>
          {p.kind === 'SCORECARD' ? 'Scorecard points' : 'Field threshold'} v{p.version}
        </h3>
        <span className={`badge ${p.state === 'ACTIVE' ? 'b-ok' : 'b-neutral'}`}>{p.state}</span>
        {p.needs_second_approver && <span className="badge b-warn">needs a second approver</span>}
      </div>
      <div className="card-body">
        <ul>
          {p.change_sentences.map((s) => (
            <li key={s}>{s}</li>
          ))}
        </ul>
        <div className="grid g-2">
          <div>
            <h4>Current</h4>
            <Values params={p.current_params} />
          </div>
          <div>
            <h4>Proposed</h4>
            <Values params={p.proposed_params} />
          </div>
        </div>
        {v && (
          <>
            <h4>Validation on the most recent 20 % ({v.n} rows)</h4>
            <div className="table-wrap">
              <table className="queue-table">
                <thead>
                  <tr>
                    <th />
                    <th>AUC</th>
                    {v.current.bands ? (
                      <>
                        <th>Bad rate High</th>
                        <th>Medium</th>
                        <th>Low</th>
                      </>
                    ) : (
                      <>
                        <th>Share to field</th>
                        <th>Good rate above</th>
                      </>
                    )}
                  </tr>
                </thead>
                <tbody>
                  {(['current', 'proposed'] as const).map((side) => (
                    <tr key={side}>
                      <td>{side}</td>
                      <td className="num">{v[side].auc ?? '—'}</td>
                      {v[side].bands ? (
                        (['HIGH', 'MEDIUM', 'LOW'] as const).map((b) => (
                          <td key={b} className="num">
                            {pct(v[side].bands?.[b].bad_rate)}
                          </td>
                        ))
                      ) : (
                        <>
                          <td className="num">{pct(v[side].field_share)}</td>
                          <td className="num">{pct(v[side].good_above)}</td>
                        </>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
        {p.impact && (
          <p>
            Of {p.impact.open_cases} open cases, <strong>{p.impact.band_changes}</strong> would change band
            and <strong>{p.impact.track_changes}</strong> would move to the field.
          </p>
        )}
        {p.fairness && (
          <>
            <h4>
              Fairness: share of High cases per state{' '}
              {p.fairness.flagged && (
                <span className="badge b-bad">a state moves more than {p.fairness.limit_points} points</span>
              )}
            </h4>
            <div className="table-wrap">
              <table className="queue-table">
                <thead>
                  <tr>
                    <th>State</th>
                    <th>Cases</th>
                    <th>Current</th>
                    <th>Proposed</th>
                    <th>Change</th>
                  </tr>
                </thead>
                <tbody>
                  {p.fairness.states.map((s) => (
                    <tr key={s.state}>
                      <td>{s.state}</td>
                      <td className="num">{s.n}</td>
                      <td className="num">{pct(s.high_share_current)}</td>
                      <td className="num">{pct(s.high_share_proposed)}</td>
                      <td className="num">
                        {s.moved_points > 0 ? '+' : ''}
                        {s.moved_points} pts {s.flagged && '⚠'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
        {p.state === 'PROPOSED' && (
          <p className="muted">
            Expires {new Date(p.expires_at).toLocaleDateString()} if not decided (R14-BR5).
          </p>
        )}
        {p.decided_by_name && (
          <p className="muted">
            Decided by {p.decided_by_name}: {p.decision_reason}
          </p>
        )}
        {canDecide && (
          <div className="btn-row">
            <input
              aria-label="Reason"
              placeholder="Reason (required)"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
            />
            <button
              type="button"
              className="btn primary"
              disabled={busy || !reason.trim()}
              onClick={() => onDecide('APPROVE', reason)}
            >
              Approve
            </button>
            <button
              type="button"
              className="btn"
              disabled={busy || !reason.trim()}
              onClick={() => onDecide('REJECT', reason)}
            >
              Reject
            </button>
          </div>
        )}
      </div>
    </div>
  )
}

export function LearningPanel({
  portfolioId,
  holdout,
  me,
  onChanged,
}: {
  portfolioId: string
  holdout: HoldoutCounts
  me: Me | undefined
  onChanged: () => void
}) {
  const [proposals, setProposals] = useState<LearningProposal[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const canRun = !!me?.permissions.includes('O77') && !!me?.lender?.demo_mode

  const load = useCallback(async () => {
    try {
      setProposals(await listLearningProposals(portfolioId))
    } catch (err) {
      setError(formatErrorMessage(err, 'Could not load learning proposals.'))
    }
  }, [portfolioId])

  useEffect(() => {
    void load()
  }, [load])

  async function act(fn: () => Promise<string>) {
    setBusy(true)
    setError('')
    setNotice('')
    try {
      setNotice(await fn())
      await load()
      onChanged()
    } catch (err) {
      setError(formatErrorMessage(err, 'The learning action failed.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="card">
      <div className="card-head">
        <h3>Learning proposals</h3>
        <span className="badge b-neutral">R14</span>
      </div>
      <div className="card-body">
        <p className="muted" style={{ marginTop: 0 }}>
          The learning job only proposes. Nothing changes until an L1 manager approves; approval rescores the
          open cases (R14-BR2, R14-BR5).
          {holdout.outcomes_simulated &&
            ' Outcomes here are simulated by the synthetic data generator (R14-BR6).'}
        </p>
        <p>
          <strong>Hold-out:</strong> {holdout.cases} of {holdout.total} cases ({pct(holdout.share)}),{' '}
          {holdout.open} open. They get no reminders; every other message still goes (R14-BR3). No lift figure
          is shown.
        </p>
        {canRun && (
          <button
            type="button"
            className="btn primary"
            disabled={busy}
            onClick={() =>
              void act(async () => {
                const r = await runLearningJob()
                return r.proposals.length
                  ? `${r.proposals.length} proposal(s) made; ${r.labels_written} label(s) written.`
                  : `No proposal: ${r.skipped.map((s) => `${s.portfolio}: ${s.reason}`).join('; ')}`
              })
            }
          >
            Run learning job now
          </button>
        )}
        {error && (
          <div className="callout bad" role="alert">
            <div>{error}</div>
          </div>
        )}
        {notice && (
          <div className="callout ok" role="status">
            <div>{notice}</div>
          </div>
        )}
        {proposals.length === 0 && <p className="muted">No proposals for this portfolio yet.</p>}
        {proposals.map((p) => (
          <ProposalCard
            key={p.id}
            p={p}
            me={me}
            busy={busy}
            onDecide={(decision, reason) =>
              void act(async () => {
                const r = await decideLearningProposal(p.id, decision, reason)
                return `Proposal v${r.version} is ${r.state}.`
              })
            }
          />
        ))}
      </div>
    </div>
  )
}

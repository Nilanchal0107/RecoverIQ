import { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { FileCheck2, SlidersHorizontal, X } from 'lucide-react'
import {
  FAIR_SCORE_BUCKETS,
  type AgentEvidenceEventsResponse,
  type FairScoreWeightsConfig,
  type LeaderboardRow,
} from '../api'
import { formatInrFromPaise, formatIstDateTime } from '../lib/format'

/** Modal showing confirmed payments and penalty audit hashes behind a W13 Fair Score row (O79, R13-AC3). */
export function EvidenceModal({
  agent,
  weightsVersion,
  evidence,
  loading,
  error,
  onClose,
}: {
  agent: LeaderboardRow
  weightsVersion: number
  evidence?: AgentEvidenceEventsResponse
  loading: boolean
  error: string
  onClose: () => void
}) {
  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Fair Score evidence"
      onClick={onClose}
    >
      <div
        className="card modal"
        style={{ width: 'min(760px, 95vw)', maxHeight: '85vh', overflow: 'auto', padding: 18 }}
        onClick={(e) => e.stopPropagation()}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <h3 style={{ margin: 0 }}>
              <FileCheck2 size={17} />
              {agent.agent_name} · Evidence
            </h3>
            <p className="muted" style={{ fontSize: 12.5, marginTop: 2 }}>
              Fair score {agent.fair_score.toFixed(2)} ({agent.rank_label}) · Weights v
              {evidence?.weights_version ?? weightsVersion}
            </p>
          </div>
          <button type="button" className="btn sm" onClick={onClose}>
            <X size={14} />
            Close
          </button>
        </div>

        {loading && <p className="muted">Loading confirmed payments and penalties…</p>}
        {error && (
          <div className="callout bad" role="alert">
            <div>{error}</div>
          </div>
        )}

        {evidence && (
          <>
            <div>
              <h4 style={{ margin: '6px 0' }}>Confirmed payments ({evidence.payments.length})</h4>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Time (IST)</th>
                      <th>Loan</th>
                      <th>Source</th>
                      <th className="r">Applied</th>
                      <th>Audit hash</th>
                    </tr>
                  </thead>
                  <tbody>
                    {evidence.payments.map((pay) => (
                      <tr key={pay.id}>
                        <td style={{ fontSize: 12.5 }}>{formatIstDateTime(pay.confirmed_at)}</td>
                        <td className="mono">
                          <Link to={`/cases/${pay.case_id}`} style={{ textDecoration: 'underline' }}>
                            ••••{pay.loan_account_last4}
                          </Link>
                        </td>
                        <td>{pay.source}</td>
                        <td className="r num">{formatInrFromPaise(pay.applied_paise)}</td>
                        <td className="mono" title={pay.audit_hash ?? undefined}>
                          {pay.audit_hash ? (
                            <Link
                              to={`/audit?entity=payment&entity_id=${pay.id}`}
                              style={{ textDecoration: 'underline' }}
                            >
                              {pay.audit_hash.slice(0, 12)}…
                            </Link>
                          ) : (
                            '—'
                          )}
                        </td>
                      </tr>
                    ))}
                    {evidence.payments.length === 0 && (
                      <tr>
                        <td colSpan={5} className="muted">
                          No confirmed payments credited in this period.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            <div>
              <h4 style={{ margin: '6px 0' }}>Penalties ({evidence.penalties.length})</h4>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Time (IST)</th>
                      <th>Loan</th>
                      <th>Type</th>
                      <th className="r">Points</th>
                      <th>Audit hash</th>
                    </tr>
                  </thead>
                  <tbody>
                    {evidence.penalties.map((pen) => (
                      <tr key={`${pen.entity}:${pen.entity_id}`}>
                        <td style={{ fontSize: 12.5 }}>{formatIstDateTime(pen.occurred_at)}</td>
                        <td className="mono">
                          <Link to={`/cases/${pen.case_id}`} style={{ textDecoration: 'underline' }}>
                            ••••{pen.loan_account_last4}
                          </Link>
                        </td>
                        <td>
                          {pen.kind} {pen.rule_ids.length > 0 && `(${pen.rule_ids.join(', ')})`}
                        </td>
                        <td className="r num b-bad">−{pen.points}</td>
                        <td className="mono" title={pen.audit_hash ?? undefined}>
                          {pen.audit_hash ? (
                            <Link
                              to={`/audit?entity=${pen.entity}&entity_id=${pen.entity_id}`}
                              style={{ textDecoration: 'underline' }}
                            >
                              {pen.audit_hash.slice(0, 12)}…
                            </Link>
                          ) : (
                            '—'
                          )}
                        </td>
                      </tr>
                    ))}
                    {evidence.penalties.length === 0 && (
                      <tr>
                        <td colSpan={5} className="muted">
                          No penalties in this period.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  )
}

/** Modal allowing an L1 manager to version-edit Fair Score weights on W13 (`O18`, `R13-BR1`). */
export function WeightsModal({
  weights,
  saving,
  error,
  onSave,
  onClose,
}: {
  weights: FairScoreWeightsConfig
  saving: boolean
  error: string
  onSave: (value: FairScoreWeightsConfig) => void
  onClose: () => void
}) {
  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const fd = new FormData(e.currentTarget)
    onSave({
      weights: Object.fromEntries(
        FAIR_SCORE_BUCKETS.map((b) => [b, Number(fd.get(`w_${b}`))]),
      ) as FairScoreWeightsConfig['weights'],
      penalties: {
        flagged_violation: Number(fd.get('p_flagged_violation')),
        agent_conduct_dispute: Number(fd.get('p_agent_conduct_dispute')),
      },
    })
  }

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Edit fair score weights"
      onClick={onClose}
    >
      <form
        className="card modal"
        style={{ width: 'min(480px, 94vw)', padding: 18 }}
        onClick={(e) => e.stopPropagation()}
        onSubmit={handleSubmit}
      >
        <h3>
          <SlidersHorizontal size={16} />
          Edit Fair Score weights
        </h3>
        <p className="muted" style={{ fontSize: 12.5 }}>
          Saves a new audited version (O18). Past months remain reproducible under previous versions.
        </p>
        {error && (
          <div className="callout bad" role="alert" style={{ marginBottom: 0 }}>
            <div>{error}</div>
          </div>
        )}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
          {FAIR_SCORE_BUCKETS.map((b) => (
            <label key={b}>
              {b.replace('_', '-')} weight (0–5)
              <input
                name={`w_${b}`}
                type="number"
                min="0"
                max="5"
                step="0.1"
                required
                defaultValue={weights.weights[b]}
              />
            </label>
          ))}
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
          <label>
            Violation penalty (0–100)
            <input
              name="p_flagged_violation"
              type="number"
              min="0"
              max="100"
              step="1"
              required
              defaultValue={weights.penalties.flagged_violation}
            />
          </label>
          <label>
            Conduct dispute penalty (0–100)
            <input
              name="p_agent_conduct_dispute"
              type="number"
              min="0"
              max="100"
              step="1"
              required
              defaultValue={weights.penalties.agent_conduct_dispute}
            />
          </label>
        </div>
        <div className="btn-row" style={{ justifyContent: 'flex-end' }}>
          <button type="button" className="btn" onClick={onClose}>
            Cancel edit
          </button>
          <button type="submit" className="btn primary" disabled={saving}>
            {saving ? 'Saving…' : 'Save new version'}
          </button>
        </div>
      </form>
    </div>
  )
}

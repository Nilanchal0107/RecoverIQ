import { useCallback, useEffect, useMemo, useState } from 'react'
import { useOutletContext, useSearchParams } from 'react-router-dom'
import { Award, CheckCircle2, Scale, SlidersHorizontal } from 'lucide-react'
import {
  FAIR_SCORE_BUCKETS,
  getAgentLeaderboardEvents,
  getLeaderboard,
  getOrgUnits,
  putSetting,
  type AgentEvidenceEventsResponse,
  type FairScoreWeightsConfig,
  type LeaderboardManagerResponse,
  type LeaderboardPeriod,
  type LeaderboardRow,
  type Me,
  type OrgTree,
} from '../api'
import { EvidenceModal, WeightsModal } from '../components/LeaderboardModals'
import { formatErrorMessage, formatInrFromPaise, formatShortDate } from '../lib/format'

/** W13 Fair Score Agent Leaderboard (O23, O79, O18; R13-BR1 – BR6). */
export default function Agents() {
  const me = useOutletContext<Me | undefined>()
  const [searchParams, setSearchParams] = useSearchParams()
  const canEditWeights = !!me?.permissions.includes('O18')

  const [period, setPeriod] = useState<LeaderboardPeriod>('CURRENT')
  const [regionId, setRegionId] = useState('')
  const [branchId, setBranchId] = useState('')
  const [tree, setTree] = useState<OrgTree>()

  const [board, setBoard] = useState<LeaderboardManagerResponse>()
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [statusMsg, setStatusMsg] = useState('')

  const [selectedAgent, setSelectedAgent] = useState<LeaderboardRow | null>(null)
  const [evidence, setEvidence] = useState<AgentEvidenceEventsResponse>()
  const [evidenceLoading, setEvidenceLoading] = useState(false)
  const [evidenceError, setEvidenceError] = useState('')

  const [weightsOpen, setWeightsOpen] = useState(false)
  const [savingWeights, setSavingWeights] = useState(false)
  const [weightsError, setWeightsError] = useState('')

  useEffect(() => {
    if (!me?.permissions.includes('O42')) return
    getOrgUnits()
      .then(setTree)
      .catch(() => undefined)
  }, [me])

  const loadBoard = useCallback(async () => {
    setError('')
    setLoading(true)
    try {
      const res = await getLeaderboard({
        period,
        region_id: regionId || undefined,
        branch_id: branchId || undefined,
      })
      if (res.view === 'MANAGER') setBoard(res)
    } catch (err) {
      setError(formatErrorMessage(err, 'Could not load the agent leaderboard.'))
    } finally {
      setLoading(false)
    }
  }, [period, regionId, branchId])

  useEffect(() => {
    void loadBoard()
  }, [loadBoard])

  const openEvidence = useCallback(
    async (row: LeaderboardRow) => {
      setSelectedAgent(row)
      setEvidence(undefined)
      setEvidenceError('')
      setEvidenceLoading(true)
      try {
        const res = await getAgentLeaderboardEvents(row.agent_id, { period })
        setEvidence(res)
      } catch (err) {
        setEvidenceError(formatErrorMessage(err, 'Could not load score evidence.'))
      } finally {
        setEvidenceLoading(false)
      }
    },
    [period],
  )

  // Deep-link from W02 agent table opens the selected agent's O79 evidence drawer directly (R12-BR4).
  useEffect(() => {
    const targetId = searchParams.get('agent_id')
    if (!targetId || !board) return
    const match = board.rows.find((r) => r.agent_id === targetId)
    if (match) {
      void openEvidence(match)
      const next = new URLSearchParams(searchParams)
      next.delete('agent_id')
      setSearchParams(next, { replace: true })
    }
  }, [board, searchParams, setSearchParams, openEvidence])

  async function saveWeights(value: FairScoreWeightsConfig) {
    setSavingWeights(true)
    setWeightsError('')
    setStatusMsg('')
    try {
      const saved = await putSetting('fair_score_weights', value)
      setWeightsOpen(false)
      setStatusMsg(`Saved Fair Score weights version v${saved.version}.`)
      await loadBoard()
    } catch (err) {
      setWeightsError(formatErrorMessage(err, 'Could not save Fair Score weights.'))
    } finally {
      setSavingWeights(false)
    }
  }

  const branchOptions = useMemo(() => {
    if (!tree) return []
    return tree.regions
      .filter((r) => !regionId || r.id === regionId)
      .flatMap((r) => r.branches)
  }, [tree, regionId])

  const maxScore = useMemo(
    () => Math.max(100, ...(board?.rows.map((r) => r.fair_score) ?? [100])),
    [board],
  )

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Agents</h1>
          <p>
            Fair score weights difficulty by allocation bucket; cases count after 7 days or confirmation. Read-only query
            computed from confirmed payments and audit events.
          </p>
        </div>
        <div className="btn-row" style={{ alignItems: 'center' }}>
          {board && (
            <span className="badge b-brand">
              <Scale size={13} />
              Weights v{board.weights_version}
            </span>
          )}
          {canEditWeights && board && (
            <button
              type="button"
              className="btn"
              onClick={() => {
                setWeightsError('')
                setWeightsOpen(true)
              }}
            >
              <SlidersHorizontal size={15} />
              Edit weights…
            </button>
          )}
        </div>
      </div>

      {(board?.is_synthetic || me?.lender?.is_synthetic || me?.lender?.demo_mode) && (
        <div className="callout" role="status" style={{ marginBottom: 16 }}>
          <Award size={16} style={{ flex: 'none', marginTop: 2 }} />
          <div>
            <b>Synthetic data</b> — provisional cash is excluded until deposit confirmation; self-cure payments count
            towards no agent.
          </div>
        </div>
      )}

      {statusMsg && (
        <div className="callout ok" role="status">
          <CheckCircle2 size={16} />
          <div>{statusMsg}</div>
        </div>
      )}

      {error && (
        <div className="callout bad" role="alert">
          <div>{error}</div>
        </div>
      )}

      <div className="card">
        <div className="toolbar">
          <div className="seg" role="group" aria-label="Leaderboard period">
            <button
              type="button"
              className={period === 'CURRENT' ? 'on' : ''}
              onClick={() => setPeriod('CURRENT')}
            >
              Show this month
            </button>
            <button
              type="button"
              className={period === 'LAST_MONTH' ? 'on' : ''}
              onClick={() => setPeriod('LAST_MONTH')}
            >
              Show last month
            </button>
          </div>

          {me?.role === 'EXEC' && tree && tree.regions.length > 1 && (
            <select
              className="select"
              aria-label="Region filter"
              value={regionId}
              onChange={(e) => {
                setRegionId(e.target.value)
                setBranchId('')
              }}
            >
              <option value="">All regions</option>
              {tree.regions.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
          )}

          {branchOptions.length > 1 && (
            <select
              className="select"
              aria-label="Branch filter"
              value={branchId}
              onChange={(e) => setBranchId(e.target.value)}
            >
              <option value="">All branches</option>
              {branchOptions.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.name}
                </option>
              ))}
            </select>
          )}

          {board && (
            <span className="muted num" style={{ marginLeft: 'auto', fontSize: 12.5 }}>
              {formatShortDate(board.from_date)} to {formatShortDate(board.to_date)} · {board.total_ranked} ranked (≥{' '}
              {board.min_cases_for_rank} counted cases)
            </span>
          )}
        </div>

        <div className="table-wrap">
          <table className="queue-table">
            <thead>
              <tr>
                <th>Rank</th>
                <th>Agent</th>
                <th>Branch</th>
                <th className="r">Fair score</th>
                <th className="r">Counted cases</th>
                <th className="r">Confirmed ₹</th>
                <th className="r">Promise kept</th>
                <th className="r">Verified visits</th>
                <th className="r">Contacts / case</th>
                <th className="r">Penalties</th>
                <th className="r">Evidence</th>
              </tr>
            </thead>
            <tbody>
              {loading && !board && (
                <tr>
                  <td colSpan={11} className="muted">
                    Loading leaderboard…
                  </td>
                </tr>
              )}
              {board?.rows.map((row) => (
                <tr key={row.agent_id} className="link" onClick={() => void openEvidence(row)}>
                  <td data-label="Rank">
                    {row.ranked ? (
                      <span className="badge b-brand num">{row.rank_label}</span>
                    ) : (
                      <span className="badge b-neutral">{row.rank_label}</span>
                    )}
                  </td>
                  <td data-label="Agent">
                    <div className="cell-main">{row.agent_name}</div>
                  </td>
                  <td className="muted" data-label="Branch">
                    {row.branch_name}
                  </td>
                  <td className="r" data-label="Fair score">
                    <div className="score" style={{ justifyContent: 'flex-end' }}>
                      <span className="num" style={{ fontWeight: 600 }}>
                        {row.fair_score.toFixed(2)}
                      </span>
                      <span className="score-bar">
                        <i
                          style={{
                            width: `${Math.min(100, Math.max(0, (row.fair_score / maxScore) * 100))}%`,
                            background: row.ranked ? 'var(--brand)' : 'var(--ink-3)',
                          }}
                        />
                      </span>
                    </div>
                  </td>
                  <td className="r num" data-label="Counted cases">
                    {row.counted_cases} / {row.total_allocated_cases}
                  </td>
                  <td className="r num" data-label="Confirmed ₹">
                    {formatInrFromPaise(row.confirmed_amount_paise)}
                  </td>
                  <td className="r num" data-label="Promise kept">
                    {row.promise_kept_rate !== null
                      ? `${Math.round(row.promise_kept_rate * 100)}% (${row.promise_kept}/${row.promise_total})`
                      : '—'}
                  </td>
                  <td className="r num" data-label="Verified visits">
                    {row.verified_visits}
                  </td>
                  <td className="r num" data-label="Contacts / case">
                    {row.contacts_per_case.toFixed(2)}
                  </td>
                  <td className="r num" data-label="Penalties">
                    {row.violation_count === 0 && row.dispute_count === 0 ? (
                      <span className="muted">0</span>
                    ) : (
                      <span className="badge b-bad">
                        {row.violation_count}V / {row.dispute_count}D
                      </span>
                    )}
                  </td>
                  <td className="r" data-label="Evidence">
                    <button
                      type="button"
                      className="btn sm"
                      onClick={(e) => {
                        e.stopPropagation()
                        void openEvidence(row)
                      }}
                    >
                      View evidence
                    </button>
                  </td>
                </tr>
              ))}
              {!loading && board && board.rows.length === 0 && (
                <tr>
                  <td colSpan={11} className="muted">
                    No active field agents in this scope.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {board && (
        <p className="footnote">
          Weights v{board.weights_version}:{' '}
          {FAIR_SCORE_BUCKETS.map((b) => `${b.replace('_', '-')} ×${board.weights.weights[b]}`).join(' · ')} · Flagged
          violation −{board.weights.penalties.flagged_violation} · Upheld AGENT_CONDUCT −
          {board.weights.penalties.agent_conduct_dispute}.
        </p>
      )}

      {selectedAgent && board && (
        <EvidenceModal
          agent={selectedAgent}
          weightsVersion={board.weights_version}
          evidence={evidence}
          loading={evidenceLoading}
          error={evidenceError}
          onClose={() => setSelectedAgent(null)}
        />
      )}

      {weightsOpen && board && (
        <WeightsModal
          weights={board.weights}
          saving={savingWeights}
          error={weightsError}
          onSave={(val) => void saveWeights(val)}
          onClose={() => setWeightsOpen(false)}
        />
      )}
    </div>
  )
}

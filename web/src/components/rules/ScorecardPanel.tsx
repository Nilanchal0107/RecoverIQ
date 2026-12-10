import type { ScorecardSummary } from '../../api'

export function ScorecardPanel({ scorecard }: { scorecard: ScorecardSummary }) {
  return (
    <div className="grid g-2">
      <div className="card">
        <div className="card-head">
          <h3>Active scorecard model</h3>
          <span className={`badge ${scorecard.v2_active ? 'b-ok' : 'b-neutral'}`}>
            {scorecard.v2_active ? `AI v${scorecard.v2_version}` : `Rules v${scorecard.version}`}
          </span>
        </div>
        <div className="card-body">
          <p className="muted" style={{ marginTop: 0 }}>
            v1 scorecard weights are read-only and never use borrower location or identity fields
            (R02-BR2, R02-BR3, R02-BR8).
          </p>
          <dl className="kv">
            <dt>DPD tiers</dt>
            <dd>
              {scorecard.params.dpd_tiers
                .map((t) => `${t.min}–${t.max ?? '+'} d: ${t.points} pts`)
                .join(' · ')}
            </dd>
            <dt>Bounces</dt>
            <dd className="num">
              +{scorecard.params.bounce_per_item} each (max {scorecard.params.bounce_max})
            </dd>
            <dt>Missed EMIs</dt>
            <dd className="num">
              +{scorecard.params.missed_per_item} each (max {scorecard.params.missed_max})
            </dd>
            <dt>Broken promises (90 d)</dt>
            <dd className="num">
              +{scorecard.params.broken_ptp_per_item} each (max {scorecard.params.broken_ptp_max})
            </dd>
            <dt>Kept promises (90 d)</dt>
            <dd className="num">-{scorecard.params.kept_ptp_deduction} each</dd>
            <dt>14-day silence</dt>
            <dd className="num">+{scorecard.params.no_answer_14d_points} pts</dd>
          </dl>
        </div>
      </div>

      <div className="card">
        <div className="card-head">
          <h3>v2 AI status</h3>
          <span className={`badge ${scorecard.v2_active ? 'b-ok' : 'b-neutral'}`}>
            {scorecard.v2_active ? 'AI v2 active' : 'v1 rules active'}
          </span>
        </div>
        <div className="card-body">
          <p className="muted" style={{ marginTop: 0 }}>
            {scorecard.v2_active
              ? `Approved v2 model (v${scorecard.v2_version}) is active for inference; v1 remains as automatic fallback.`
              : 'No approved v2 model is active on this portfolio. All cases score deterministically with v1 rules in the API.'}
          </p>
        </div>
      </div>
    </div>
  )
}

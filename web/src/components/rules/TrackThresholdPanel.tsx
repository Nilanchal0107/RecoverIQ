import { FormEvent } from 'react'
import { Lock } from 'lucide-react'
import type { PortfolioRule } from '../../api'
import { formatIstDateTime } from '../../lib/format'

export function TrackThresholdPanel({
  rules,
  thresholdInput,
  canEdit,
  busy,
  onThresholdChange,
  onSubmit,
}: {
  rules: PortfolioRule[]
  thresholdInput: string
  canEdit: boolean
  busy: boolean
  onThresholdChange: (value: string) => void
  onSubmit: (event: FormEvent) => void
}) {
  const byKind = new Map(rules.map((r) => [r.kind, r]))
  const trackRule = byKind.get('TRACK_THRESHOLD')
  const windowRule = byKind.get('CONTACT_WINDOW')
  const capsRule = byKind.get('CONTACT_CAPS')
  const meetingRule = byKind.get('MFI_MEETING_GATE')

  return (
    <div className="grid g-2">
      <form className="card" onSubmit={onSubmit}>
        <div className="card-head">
          <h3>High-band track threshold</h3>
          <span className="mono badge b-neutral">
            {trackRule ? `v${trackRule.version}` : 'v1'} · R03-BR2
          </span>
        </div>
        <div className="card-body">
          <p className="muted" style={{ marginTop: 0 }}>
            Open unpinned cases at or above this score go to <b>FIELD</b>; cases flagged by the
            Default rule also go to <b>FIELD</b>; all others enter <b>DIGITAL</b> self-cure.
            Updating the threshold evaluates open unpinned cases immediately.
          </p>
          <label>
            Track threshold (integer 0–100)
            <input
              type="number"
              min={0}
              max={100}
              step={1}
              disabled={!canEdit || busy}
              value={thresholdInput}
              onChange={(e) => onThresholdChange(e.target.value)}
            />
          </label>
          {trackRule && (
            <div className="cell-sub" style={{ marginTop: 8 }}>
              Last updated {formatIstDateTime(trackRule.created_at)}
              {trackRule.created_by_name ? ` by ${trackRule.created_by_name}` : ' (seeded default)'}
            </div>
          )}
          <div className="btn-row" style={{ marginTop: 14 }}>
            {canEdit ? (
              <button type="submit" className="btn primary" disabled={busy}>
                {busy ? 'Saving…' : 'Save threshold'}
              </button>
            ) : (
              <span className="muted" style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                <Lock size={14} /> Only L1 managers can update portfolio rules (R17)
              </span>
            )}
          </div>
        </div>
      </form>

      <div className="card">
        <div className="card-head">
          <h3>Portfolio compliance &amp; self-cure summary</h3>
          <span className="badge b-neutral">E21</span>
        </div>
        <div className="card-body">
          <dl className="kv">
            <dt>Contact window</dt>
            <dd className="num">
              {String(windowRule?.params.start ?? '08:00')}–{String(windowRule?.params.end ?? '19:00')}{' '}
              IST (CR-01)
            </dd>
            <dt>Contact caps</dt>
            <dd className="num">
              {String(capsRule?.params.daily ?? 3)}/day · {String(capsRule?.params.weekly ?? 10)}/week
              (CR-06)
            </dd>
            <dt>MFI meeting gate</dt>
            <dd>{meetingRule?.params.enabled ? 'Enabled (R15-BR6)' : 'Off for this product'}</dd>
            <dt>Auto move to FIELD</dt>
            <dd>
              Day 14 without payment or promise · 2nd broken promise in 60 d · all enabled channels
              opted out (R03-BR3)
            </dd>
          </dl>
        </div>
      </div>
    </div>
  )
}

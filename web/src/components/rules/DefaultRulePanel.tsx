import { FormEvent } from 'react'
import { Info, Lock } from 'lucide-react'
import type { DefaultRule, DefaultRulePreviewResult } from '../../api'
import { formatInrFromPaise, formatIstDateTime } from '../../lib/format'

export type DefaultRuleDraft = {
  missedOn: boolean
  missedVal: string
  dpdOn: boolean
  dpdVal: string
  amtOn: boolean
  amtRupees: string
}

export function DefaultRulePanel({
  activeRule,
  portfolioName,
  draft,
  preview,
  canEdit,
  busy,
  onDraftChange,
  onPreview,
  onConfirm,
}: {
  activeRule: DefaultRule
  portfolioName: string
  draft: DefaultRuleDraft
  preview: DefaultRulePreviewResult | null
  canEdit: boolean
  busy: boolean
  onDraftChange: (next: DefaultRuleDraft) => void
  onPreview: () => void
  onConfirm: (event: FormEvent) => void
}) {
  const rows: {
    label: string
    on: boolean
    val: string
    min: number
    max?: number
    onToggle: (checked: boolean) => void
    onVal: (v: string) => void
  }[] = [
    {
      label: 'Missed EMIs ≥ (allowed 1–24)',
      on: draft.missedOn,
      val: draft.missedVal,
      min: 1,
      max: 24,
      onToggle: (missedOn) => onDraftChange({ ...draft, missedOn }),
      onVal: (missedVal) => onDraftChange({ ...draft, missedVal }),
    },
    {
      label: 'Days past due > (allowed 1–720)',
      on: draft.dpdOn,
      val: draft.dpdVal,
      min: 1,
      max: 720,
      onToggle: (dpdOn) => onDraftChange({ ...draft, dpdOn }),
      onVal: (dpdVal) => onDraftChange({ ...draft, dpdVal }),
    },
    {
      label: 'Overdue amount ≥ ₹ (allowed ≥ ₹1)',
      on: draft.amtOn,
      val: draft.amtRupees,
      min: 1,
      onToggle: (amtOn) => onDraftChange({ ...draft, amtOn }),
      onVal: (amtRupees) => onDraftChange({ ...draft, amtRupees }),
    },
  ]

  return (
    <div className="grid g-2">
      <form className="card" onSubmit={onConfirm}>
        <div className="card-head">
          <h3>Default classification rule</h3>
          <span className="mono badge b-neutral">v{activeRule.version} · R18-BR4</span>
        </div>
        <div className="card-body">
          <p className="muted" style={{ marginTop: 0 }}>
            Conditions are ORed: any enabled condition sets <code>default_flag</code>, tags cases
            with a Default badge, and routes unpinned open cases to <b>FIELD</b> without altering
            their score. You must preview impact before confirming.
          </p>

          <div style={{ display: 'grid', gap: 12 }}>
            {rows.map((row) => (
              <div
                key={row.label}
                style={{ display: 'grid', gridTemplateColumns: '1fr 140px', gap: 10, alignItems: 'end' }}
              >
                <label style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <input
                    type="checkbox"
                    disabled={!canEdit || busy}
                    checked={row.on}
                    onChange={(e) => row.onToggle(e.target.checked)}
                  />
                  <span>{row.label}</span>
                </label>
                <input
                  type="number"
                  min={row.min}
                  max={row.max}
                  disabled={!row.on || !canEdit || busy}
                  value={row.val}
                  onChange={(e) => row.onVal(e.target.value)}
                />
              </div>
            ))}
          </div>

          {activeRule.created_by_name && (
            <div className="cell-sub" style={{ marginTop: 10 }}>
              Active since {formatIstDateTime(activeRule.created_at)} by {activeRule.created_by_name}
            </div>
          )}

          <div className="btn-row" style={{ marginTop: 14 }}>
            {canEdit ? (
              <>
                <button type="button" className="btn" disabled={busy} onClick={onPreview}>
                  {busy && !preview ? 'Previewing…' : 'Preview impact'}
                </button>
                <button type="submit" className="btn primary" disabled={!preview || busy}>
                  {busy && preview ? 'Applying…' : 'Confirm'}
                </button>
              </>
            ) : (
              <span className="muted" style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                <Lock size={14} /> Only L1 managers can edit the default rule (R18-BR4)
              </span>
            )}
          </div>
        </div>
      </form>

      <div className="card">
        <div className="card-head">
          <h3>Impact preview</h3>
          <span className="badge b-neutral">Required before confirm</span>
        </div>
        <div className="card-body">
          {preview ? (
            <>
              <div className="callout warn" style={{ marginBottom: 14 }}>
                <Info size={16} />
                <div>
                  <b>{preview.would_set + preview.would_clear} open case(s) would change</b> if
                  confirmed ({preview.would_move_to_field} moving to FIELD).
                </div>
              </div>
              <dl className="kv">
                <dt>Would set default flag</dt>
                <dd className="num">{preview.would_set}</dd>
                <dt>Would clear default flag</dt>
                <dd className="num">{preview.would_clear}</dd>
                <dt>Would move to FIELD</dt>
                <dd className="num">{preview.would_move_to_field}</dd>
              </dl>
            </>
          ) : (
            <>
              <p className="muted" style={{ marginTop: 0 }}>
                Click <b>Preview impact</b> to simulate this rule across open cases in{' '}
                {portfolioName} before confirming.
              </p>
              <dl className="kv">
                <dt>Last confirmed impact</dt>
                <dd className="num">
                  +{activeRule.preview.would_set} set / -{activeRule.preview.would_clear} cleared /{' '}
                  {activeRule.preview.would_move_to_field} moved to FIELD
                </dd>
                <dt>Overdue threshold in active rule</dt>
                <dd className="num">
                  {activeRule.params.overdue_amount_gte.on &&
                  activeRule.params.overdue_amount_gte.value !== null
                    ? formatInrFromPaise(activeRule.params.overdue_amount_gte.value)
                    : 'Off'}
                </dd>
              </dl>
            </>
          )}
        </div>
      </div>
    </div>
  )
}

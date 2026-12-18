import { FormEvent, useCallback, useEffect, useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import { CheckCircle2 } from 'lucide-react'
import {
  applyDefaultRule,
  getOrgUnits,
  getPortfolioRules,
  previewDefaultRule,
  updatePortfolioRule,
  type DefaultRuleParams,
  type DefaultRulePreviewResult,
  type Me,
  type OrgPortfolio,
  type PortfolioRulesBundle,
} from '../api'
import { DefaultRulePanel, type DefaultRuleDraft } from '../components/rules/DefaultRulePanel'
import { LearningPanel } from '../components/rules/LearningPanel'
import { ScorecardPanel } from '../components/rules/ScorecardPanel'
import { TrackThresholdPanel } from '../components/rules/TrackThresholdPanel'
import { formatErrorMessage } from '../lib/format'

type Tab = 'scorecard' | 'tracks' | 'default' | 'learning'

export default function Rules() {
  const me = useOutletContext<Me | undefined>()
  const [tab, setTab] = useState<Tab>('tracks')
  const [portfolios, setPortfolios] = useState<OrgPortfolio[]>([])
  const [portfolioId, setPortfolioId] = useState('')
  const [bundle, setBundle] = useState<PortfolioRulesBundle | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const [thresholdInput, setThresholdInput] = useState('70')
  const [trackBusy, setTrackBusy] = useState(false)

  const [defaultDraft, setDefaultDraft] = useState<DefaultRuleDraft>({
    missedOn: true,
    missedVal: '3',
    dpdOn: true,
    dpdVal: '90',
    amtOn: false,
    amtRupees: '1000',
  })
  const [preview, setPreview] = useState<DefaultRulePreviewResult | null>(null)
  const [defaultBusy, setDefaultBusy] = useState(false)

  const canEditTrack = !!me?.permissions.includes('O17')
  const canEditDefault = !!me?.permissions.includes('O21')

  useEffect(() => {
    let active = true
    ;(async () => {
      try {
        const tree = await getOrgUnits()
        if (!active) return
        const list = tree.portfolios ?? []
        setPortfolios(list)
        if (list.length > 0) setPortfolioId((prev) => prev || list[0].id)
        else setLoading(false)
      } catch (err) {
        if (!active) return
        setError(formatErrorMessage(err, 'Could not load portfolios.'))
        setLoading(false)
      }
    })()
    return () => {
      active = false
    }
  }, [])

  const syncDrafts = (next: PortfolioRulesBundle) => {
    const trackRule = next.rules.find((r) => r.kind === 'TRACK_THRESHOLD')
    setThresholdInput(String(trackRule?.params.threshold ?? 70))

    const dp = next.default_rule.params
    setDefaultDraft({
      missedOn: dp.missed_emis_gte.on,
      missedVal: String(dp.missed_emis_gte.value ?? 3),
      dpdOn: dp.dpd_gt.on,
      dpdVal: String(dp.dpd_gt.value ?? 90),
      amtOn: dp.overdue_amount_gte.on,
      amtRupees:
        dp.overdue_amount_gte.value !== null
          ? String(Math.round(dp.overdue_amount_gte.value / 100))
          : '1000',
    })
    setPreview(null)
  }

  const loadRules = useCallback(async (pid: string) => {
    if (!pid) return
    setLoading(true)
    setError('')
    try {
      const next = await getPortfolioRules(pid)
      setBundle(next)
      syncDrafts(next)
    } catch (err) {
      setError(formatErrorMessage(err, 'Could not load portfolio rules.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (portfolioId) void loadRules(portfolioId)
  }, [portfolioId, loadRules])

  function buildDefaultParams(): DefaultRuleParams {
    const parseOpt = (on: boolean, raw: string) => {
      if (!on) return { on: false, value: null }
      const n = Number(raw)
      return { on: true, value: Number.isFinite(n) ? Math.trunc(n) : -1 }
    }
    return {
      missed_emis_gte: parseOpt(defaultDraft.missedOn, defaultDraft.missedVal),
      dpd_gt: parseOpt(defaultDraft.dpdOn, defaultDraft.dpdVal),
      overdue_amount_gte: defaultDraft.amtOn
        ? {
            on: true,
            value: Number.isFinite(Number(defaultDraft.amtRupees))
              ? Math.round(Number(defaultDraft.amtRupees) * 100)
              : -1,
          }
        : { on: false, value: null },
    }
  }

  async function saveThreshold(e: FormEvent) {
    e.preventDefault()
    if (!portfolioId) return
    setError('')
    setNotice('')
    setTrackBusy(true)
    try {
      const updated = await updatePortfolioRule(portfolioId, 'TRACK_THRESHOLD', {
        threshold: Number(thresholdInput),
      })
      setNotice(`Track threshold updated to ${String(updated.params.threshold)} (v${updated.version}).`)
      await loadRules(portfolioId)
    } catch (err) {
      setError(formatErrorMessage(err, 'Could not save track threshold.'))
    } finally {
      setTrackBusy(false)
    }
  }

  async function handlePreview() {
    if (!portfolioId) return
    setError('')
    setNotice('')
    setDefaultBusy(true)
    try {
      const result = await previewDefaultRule(portfolioId, buildDefaultParams())
      setPreview(result)
    } catch (err) {
      setPreview(null)
      setError(formatErrorMessage(err, 'Could not preview default rule.'))
    } finally {
      setDefaultBusy(false)
    }
  }

  async function handleConfirmDefault(e: FormEvent) {
    e.preventDefault()
    if (!portfolioId || !preview) return
    setError('')
    setNotice('')
    setDefaultBusy(true)
    try {
      const applied = await applyDefaultRule(portfolioId, {
        params: buildDefaultParams(),
        preview_id: preview.preview_id,
      })
      setNotice(
        `Default rule updated to v${applied.version} · ${applied.changed ?? 0} open case(s) changed.`,
      )
      await loadRules(portfolioId)
    } catch (err) {
      setError(formatErrorMessage(err, 'Could not confirm default rule change.'))
    } finally {
      setDefaultBusy(false)
    }
  }

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Scoring, tracks &amp; default rule</h1>
          <p>Portfolio rule configuration, impact previews, and model status (W11)</p>
        </div>
        <div className="btn-row" style={{ alignItems: 'center' }}>
          <select
            className="select"
            aria-label="Portfolio"
            value={portfolioId}
            onChange={(e) => {
              setNotice('')
              setPortfolioId(e.target.value)
            }}
          >
            {portfolios.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} ({p.code})
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="btn-row" style={{ marginBottom: 16 }}>
        {(
          [
            ['scorecard', 'Scorecard'],
            ['tracks', 'Tracks'],
            ['default', 'Default rule'],
            ['learning', 'Learning'],
          ] as [Tab, string][]
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            className={`btn ${tab === key ? 'primary' : ''}`}
            onClick={() => {
              setError('')
              setTab(key)
            }}
          >
            {label}
          </button>
        ))}
      </div>

      {error && (
        <div className="callout bad" role="alert">
          <div>{error}</div>
        </div>
      )}

      {notice && (
        <div className="callout ok" role="status">
          <CheckCircle2 size={16} />
          <div>{notice}</div>
        </div>
      )}

      {loading || !bundle ? (
        <div className="card card-body muted">Loading portfolio rules…</div>
      ) : (
        <>
          {tab === 'scorecard' && <ScorecardPanel scorecard={bundle.scorecard} />}
          {tab === 'tracks' && (
            <TrackThresholdPanel
              rules={bundle.rules}
              thresholdInput={thresholdInput}
              canEdit={canEditTrack}
              busy={trackBusy}
              onThresholdChange={setThresholdInput}
              onSubmit={saveThreshold}
            />
          )}
          {tab === 'default' && (
            <DefaultRulePanel
              activeRule={bundle.default_rule}
              portfolioName={bundle.portfolio.name}
              draft={defaultDraft}
              preview={preview}
              canEdit={canEditDefault}
              busy={defaultBusy}
              onDraftChange={(next) => {
                setDefaultDraft(next)
                if (preview) setPreview(null)
                if (notice) setNotice('')
              }}
              onPreview={() => void handlePreview()}
              onConfirm={handleConfirmDefault}
            />
          )}
          {tab === 'learning' && (
            <LearningPanel
              portfolioId={portfolioId}
              holdout={bundle.holdout}
              me={me}
              onChanged={() => void loadRules(portfolioId)}
            />
          )}
        </>
      )}
    </div>
  )
}

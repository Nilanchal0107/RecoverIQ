import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useOutletContext } from 'react-router-dom'
import { Activity, ArrowUpRight, Radio, RefreshCw } from 'lucide-react'
import {
  Bar,
  BarChart,
  Cell,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  getDashboardSummary,
  getOrgUnits,
  subscribeDashboardLive,
  type AssetTag,
  type DashboardBranchCount,
  type DashboardLivePin,
  type DashboardSummary,
  type Me,
  type OrgTree,
} from '../api'
import DashboardMap from '../components/DashboardMap'
import TodayModal, { type TodayKind } from '../components/TodayModal'
import { withDemoToday } from '../data/demo'
import {
  formatAsOfClock,
  formatErrorMessage,
  formatInrFromPaise,
  formatIstDateTime,
  formatPct,
  formatShortDate,
} from '../lib/format'

const AUTO_REFRESH_MS = 5 * 60 * 1000  // R12-BR3: auto-refresh period metrics every 5 minutes

// Okabe-Ito colorblind-safe palette; amber fill pairs with an outline stroke (Design System §2).
const BUCKET_STYLE: Record<AssetTag, { fill: string; stroke: string }> = {
  STANDARD: { fill: '#009E73', stroke: '#009E73' },
  SMA_0: { fill: '#0072B2', stroke: '#0072B2' },
  SMA_1: { fill: '#E69F00', stroke: '#8a5d00' },
  SMA_2: { fill: '#D55E00', stroke: '#D55E00' },
  NPA: { fill: '#B2412F', stroke: '#B2412F' },
}

/** W02 Role-scoped Executive, Regional, and Branch Dashboard (O2, O49; R12-BR1 – BR4). */
export default function Overview() {
  const nav = useNavigate()
  const me = useOutletContext<Me | undefined>()
  const [tree, setTree] = useState<OrgTree>()
  const [summary, setSummary] = useState<DashboardSummary>()
  const [fromDate, setFromDate] = useState('')
  const [toDate, setToDate] = useState('')
  const [orgUnitId, setOrgUnitId] = useState('')
  const [portfolioId, setPortfolioId] = useState('')

  const [livePins, setLivePins] = useState<DashboardLivePin[]>([])
  const [liveBranchCounts, setLiveBranchCounts] = useState<DashboardBranchCount[]>([])
  const [liveVisits, setLiveVisits] = useState(0)
  const [liveCalls, setLiveCalls] = useState(0)
  const [livePaymentsCount, setLivePaymentsCount] = useState(0)
  const [livePaymentsAmount, setLivePaymentsAmount] = useState(0)
  const [liveAsOf, setLiveAsOf] = useState('')
  const [sseConnected, setSseConnected] = useState(false)

  const [todayList, setTodayList] = useState<TodayKind | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!me?.permissions.includes('O42')) return
    getOrgUnits()
      .then(setTree)
      .catch(() => undefined)
  }, [me])

  const loadSummary = useCallback(async () => {
    setError('')
    setLoading(true)
    try {
      const data = withDemoToday(
        await getDashboardSummary({
          from: fromDate || undefined,
          to: toDate || undefined,
          org_unit_id: orgUnitId || undefined,
          portfolio_id: portfolioId || undefined,
        }),
      )
      setSummary(data)
      setLivePins(data.today.pins)
      setLiveBranchCounts(data.today.branch_counts)
      setLiveVisits(data.today.visits_count)
      setLiveCalls(data.today.calls_count)
      setLivePaymentsCount(data.today.payments_count)
      setLivePaymentsAmount(data.today.payments_amount_paise)
      setLiveAsOf(data.as_of)
    } catch (err) {
      setError(formatErrorMessage(err, 'Could not load the dashboard summary.'))
    } finally {
      setLoading(false)
    }
  }, [fromDate, toDate, orgUnitId, portfolioId])

  useEffect(() => {
    void loadSummary()
  }, [loadSummary])

  // R12-BR3: periodic 5-minute refresh for period metrics.
  useEffect(() => {
    const timer = setInterval(() => {
      void loadSummary()
    }, AUTO_REFRESH_MS)
    return () => clearInterval(timer)
  }, [loadSummary])

  // R12-BR3 / O49: live SSE stream for today's check-in pins (or EXEC branch counts), calls, and confirmed payments.
  useEffect(() => {
    if (!me?.permissions.includes('O49')) return
    return subscribeDashboardLive(
      { org_unit_id: orgUnitId || undefined },
      (event) => {
        setLiveAsOf(event.at)
        if (event.type === 'visit.recorded') {
          setLiveVisits((n) => n + (event.count_delta ?? 1))
          if (event.pin) {
            const newPin = event.pin
            setLivePins((prev) =>
              prev.some((p) => p.visit_id === newPin.visit_id) ? prev : [newPin, ...prev].slice(0, 500),
            )
          } else if (event.branch_id) {
            setLiveBranchCounts((prev) =>
              prev.map((b) =>
                b.branch_id === event.branch_id
                  ? { ...b, visits_today: b.visits_today + (event.count_delta ?? 1) }
                  : b,
              ),
            )
          }
        } else if (event.type === 'call.completed') {
          setLiveCalls((n) => n + 1)
        } else if (event.type === 'payment.confirmed') {
          setLivePaymentsCount((n) => n + 1)
          setLivePaymentsAmount((amt) => amt + (event.amount_paise ?? 0))
          void loadSummary()
        }
      },
      setSseConnected,
    )
  }, [me, orgUnitId, loadSummary])

  const unitOptions = useMemo(() => {
    if (!tree) return []
    const items: { id: string; label: string }[] = []
    for (const r of tree.regions) {
      if (me?.role === 'EXEC') items.push({ id: r.id, label: `Region: ${r.name}` })
      for (const b of r.branches) {
        items.push({ id: b.id, label: me?.role === 'EXEC' ? `Branch: ${b.name}` : b.name })
      }
    }
    return items
  }, [tree, me?.role])

  const roleSubtitle =
    me?.role === 'EXEC'
      ? 'Whole-lender portfolio and regional overview (aggregate branch pin counts)'
      : me?.role === 'L1'
        ? 'Regional overview broken down by branch'
        : 'Branch collections and live field overview'

  // Demo mode lists the sample entries here; they are not in the audit log.
  const openToday = (kind: TodayKind) => {
    if (summary?.demo_mode) setTodayList(kind)
    else if (summary) nav(summary.today.drilldown[kind].web_route)
  }

  const asOfDisplay = liveAsOf || summary?.as_of
  const totalAgeingOverdue = summary?.ageing.reduce((acc, row) => acc + row.overdue_amount, 0) ?? 0

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Overview</h1>
          <p>{roleSubtitle}</p>
        </div>
        <div className="btn-row" style={{ alignItems: 'center' }}>
          <span
            className={`badge ${sseConnected ? 'b-ok' : 'b-neutral'}`}
            title="Live SSE stream (O49) updates check-ins, calls, and confirmed payments automatically"
          >
            <Radio size={12} />
            {sseConnected ? 'Live stream' : 'Connecting…'}
          </span>
          {asOfDisplay && (
            <span className="badge b-neutral num" data-testid="as-of-clock">
              As of {formatAsOfClock(asOfDisplay)} IST
            </span>
          )}
          <button type="button" className="btn" onClick={() => void loadSummary()} disabled={loading}>
            <RefreshCw size={15} />
            Refresh metrics
          </button>
        </div>
      </div>

      {(summary?.is_synthetic || me?.lender?.is_synthetic || me?.lender?.demo_mode) && (
        <div className="callout" role="status" style={{ marginBottom: 16 }}>
          <Activity size={16} style={{ flex: 'none', marginTop: 2 }} />
          <div>
            <b>Synthetic data</b> — figures, repayments, and check-ins come from the synthetic demo lender dataset. Only{' '}
            <b>confirmed</b> payments count towards recovery metrics.
          </div>
        </div>
      )}

      {error && (
        <div className="callout bad" role="alert" style={{ marginBottom: 16 }}>
          <div>{error}</div>
        </div>
      )}

      <div className="card" style={{ marginBottom: 16 }}>
        <div className="toolbar">
          <label className="muted" style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12.5 }}>
            From
            <input
              type="date"
              className="select"
              aria-label="Period start"
              value={fromDate || summary?.period.from || ''}
              onChange={(e) => setFromDate(e.target.value)}
            />
          </label>
          <label className="muted" style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12.5 }}>
            To
            <input
              type="date"
              className="select"
              aria-label="Period end"
              value={toDate || summary?.period.to || ''}
              onChange={(e) => setToDate(e.target.value)}
            />
          </label>
          {(fromDate || toDate) && (
            <button
              type="button"
              className="btn sm"
              onClick={() => {
                setFromDate('')
                setToDate('')
              }}
            >
              Reset to this month
            </button>
          )}
          {unitOptions.length > 1 && (
            <select
              className="select"
              aria-label="Org unit scope"
              value={orgUnitId}
              onChange={(e) => setOrgUnitId(e.target.value)}
            >
              <option value="">All units in my scope</option>
              {unitOptions.map((opt) => (
                <option key={opt.id} value={opt.id}>
                  {opt.label}
                </option>
              ))}
            </select>
          )}
          {(summary?.portfolios.length ?? 0) > 1 && (
            <select
              className="select"
              aria-label="Portfolio filter"
              value={portfolioId}
              onChange={(e) => setPortfolioId(e.target.value)}
            >
              <option value="">All portfolios</option>
              {summary?.portfolios.map((pf) => (
                <option key={pf.id} value={pf.id}>
                  {pf.code} · {pf.name}
                </option>
              ))}
            </select>
          )}
        </div>
      </div>

      {loading && !summary && (
        <div className="card card-body muted" style={{ marginBottom: 16 }}>
          Loading dashboard metrics…
        </div>
      )}

      {summary && (
        <>
          <div className="grid g-kpi" style={{ marginBottom: 16 }}>
            <button
              type="button"
              className="card kpi"
              style={{ textAlign: 'left', border: '1px solid var(--line)' }}
              onClick={() => nav(summary.collection_rate.drilldown.web_route)}
            >
              <div className="label" style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span>Collection rate</span>
                <ArrowUpRight size={13} />
              </div>
              <div className="value num">{formatPct(summary.collection_rate.rate)}</div>
              <div className="delta muted num">
                {formatInrFromPaise(summary.collection_rate.collected_paise)} /{' '}
                {formatInrFromPaise(summary.collection_rate.due_paise)}
              </div>
            </button>

            <button
              type="button"
              className="card kpi"
              style={{ textAlign: 'left', border: '1px solid var(--line)' }}
              onClick={() => nav(summary.collection_rate.drilldown.web_route)}
            >
              <div className="label" style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span>Confirmed collected</span>
                <ArrowUpRight size={13} />
              </div>
              <div className="value num">{formatInrFromPaise(summary.collection_rate.collected_paise)}</div>
              <div className="delta up">Confirmed payments only</div>
            </button>

            <button
              type="button"
              className="card kpi"
              style={{ textAlign: 'left', border: '1px solid var(--line)' }}
              onClick={() => nav(summary.resolution_rate.drilldown.web_route)}
            >
              <div className="label" style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span>Resolution rate</span>
                <ArrowUpRight size={13} />
              </div>
              <div className="value num">{formatPct(summary.resolution_rate.rate)}</div>
              <div className="delta muted num">
                {summary.resolution_rate.resolved_count} of {summary.resolution_rate.open_count} open
              </div>
            </button>

            <button
              type="button"
              className="card kpi"
              style={{ textAlign: 'left', border: '1px solid var(--line)' }}
              onClick={() => nav(summary.roll_rate.drilldown.web_route)}
            >
              <div className="label" style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span>Roll rate (30d)</span>
                <ArrowUpRight size={13} />
              </div>
              <div className="value num">{formatPct(summary.roll_rate.rate)}</div>
              <div className="delta muted num">
                {summary.roll_rate.rolled_count} of {summary.roll_rate.total_count} rolled worse
              </div>
            </button>

            <button
              type="button"
              className="card kpi"
              style={{ textAlign: 'left', border: '1px solid var(--line)' }}
              onClick={() =>
                summary.cost_per_recovery
                  ? nav(summary.cost_per_recovery.drilldown.web_route)
                  : nav('/settings')
              }
            >
              <div className="label" style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span>Cost per recovery</span>
                <ArrowUpRight size={13} />
              </div>
              {summary.cost_per_recovery ? (
                <>
                  <div className="value num">
                    {summary.cost_per_recovery.per_100_recovered_inr !== null
                      ? `₹${summary.cost_per_recovery.per_100_recovered_inr.toFixed(2)}`
                      : '—'}
                  </div>
                  <div className="delta muted num">
                    per ₹100 · {summary.cost_per_recovery.unit_costs_label}
                  </div>
                </>
              ) : (
                <>
                  <div className="value" style={{ fontSize: 16 }}>
                    Set unit costs
                  </div>
                  <div className="delta muted">Configure unit costs (W19)</div>
                </>
              )}
            </button>

            <button
              type="button"
              className="card kpi"
              style={{ textAlign: 'left', border: '1px solid var(--line)' }}
              onClick={() => openToday('payments')}
            >
              <div className="label" style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span>Confirmed today</span>
                <ArrowUpRight size={13} />
              </div>
              <div className="value num">{formatInrFromPaise(livePaymentsAmount)}</div>
              <div className="delta muted num">
                {livePaymentsCount} {livePaymentsCount === 1 ? 'payment' : 'payments'} today
              </div>
            </button>
          </div>

          <div className="grid g-2-1" style={{ marginBottom: 16 }}>
            <section className="card">
              <div className="card-head">
                <div>
                  <h3>Today&apos;s live field activity</h3>
                  <span className="sub">
                    {summary.today.mode === 'BRANCH_COUNTS'
                      ? 'Executive aggregate: branch check-in counts only (no individual pins)'
                      : 'Verified check-ins since midnight IST · borrower identity masked'}
                  </span>
                </div>
                <div className="btn-row">
                  <button
                    type="button"
                    className="btn sm"
                    onClick={() => openToday('visits')}
                  >
                    View {liveVisits} visits
                  </button>
                  <button
                    type="button"
                    className="btn sm"
                    onClick={() => openToday('calls')}
                  >
                    View {liveCalls} calls
                  </button>
                  <button
                    type="button"
                    className="btn sm"
                    onClick={() => openToday('payments')}
                  >
                    View {livePaymentsCount} payments
                  </button>
                </div>
              </div>
              <div className="card-body" style={{ padding: 0, marginTop: 12 }}>
                <DashboardMap
                  mode={summary.today.mode}
                  pins={livePins}
                  branchCounts={liveBranchCounts}
                />
              </div>
            </section>

            <section className="card">
              <div className="card-head">
                <h3>Delinquency ageing</h3>
                <span className="sub num">{formatInrFromPaise(totalAgeingOverdue)} open overdue</span>
              </div>
              <div className="card-body">
                <div style={{ width: '100%', height: 170 }}>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={summary.ageing.map((a) => ({
                        ...a,
                        overdueInr: Math.round(a.overdue_amount / 100),
                      }))}
                      margin={{ top: 18, right: 8, left: 0, bottom: 2 }}
                    >
                      <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                      <YAxis hide />
                      <Tooltip
                        formatter={(val) => [`₹${Number(val).toLocaleString('en-IN')}`, 'Overdue']}
                        labelFormatter={(label) => `Bucket ${label}`}
                      />
                      <Bar
                        dataKey="overdueInr"
                        radius={[4, 4, 0, 0]}
                        strokeWidth={1.5}
                        onClick={(_bar, idx) => {
                          const target = summary.ageing[idx]
                          if (target?.drilldown?.web_route) nav(target.drilldown.web_route)
                        }}
                        style={{ cursor: 'pointer' }}
                      >
                        <LabelList dataKey="count" position="top" style={{ fontSize: 12, fill: '#4a4f4d' }} />
                        {summary.ageing.map((entry) => (
                          <Cell
                            key={entry.bucket}
                            fill={BUCKET_STYLE[entry.bucket].fill}
                            stroke={BUCKET_STYLE[entry.bucket].stroke}
                          />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>

                <div className="rows" style={{ marginTop: 8 }}>
                  {summary.ageing.map((row) => (
                    <div
                      key={row.bucket}
                      role="button"
                      tabIndex={0}
                      onClick={() => nav(row.drilldown.web_route)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' || e.key === ' ') nav(row.drilldown.web_route)
                      }}
                      style={{ cursor: 'pointer' }}
                    >
                      <span className="dot" style={{ color: BUCKET_STYLE[row.bucket].fill }} />
                      <span style={{ fontWeight: 500 }}>{row.label}</span>
                      <span className="muted num" style={{ marginLeft: 'auto' }}>
                        {row.count} {row.count === 1 ? 'case' : 'cases'}
                      </span>
                      <span className="num" style={{ minWidth: 90, textAlign: 'right', fontWeight: 500 }}>
                        {formatInrFromPaise(row.overdue_amount)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </section>
          </div>

          {me?.role === 'EXEC' && summary.by_region.length > 0 && (
            <section className="card" style={{ marginBottom: 16 }}>
              <div className="card-head">
                <h3>By region</h3>
                <span className="sub">Click a row to drill through to cases in that region</span>
              </div>
              <div className="table-wrap" style={{ marginTop: 10 }}>
                <table className="queue-table">
                  <thead>
                    <tr>
                      <th>Region</th>
                      <th className="r">Open cases</th>
                      <th className="r">Open overdue</th>
                      <th className="r">Confirmed collected</th>
                      <th className="r">Collection rate</th>
                      <th className="r">Resolution rate</th>
                    </tr>
                  </thead>
                  <tbody>
                    {summary.by_region.map((row) => (
                      <tr key={row.region_id} className="link" onClick={() => nav(row.drilldown.web_route)}>
                        <td className="cell-main" data-label="Region">
                          {row.region_name}
                        </td>
                        <td className="r num" data-label="Open cases">
                          {row.open_cases}
                        </td>
                        <td className="r num" data-label="Open overdue">
                          {formatInrFromPaise(row.open_overdue_paise)}
                        </td>
                        <td className="r num" data-label="Confirmed collected">
                          {formatInrFromPaise(row.confirmed_collected_paise)}
                        </td>
                        <td className="r num" data-label="Collection rate">
                          {formatPct(row.collection_rate)}
                        </td>
                        <td className="r num" data-label="Resolution rate">
                          {formatPct(row.resolution_rate)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {me?.role === 'L1' && summary.by_branch.length > 0 && (
            <section className="card" style={{ marginBottom: 16 }}>
              <div className="card-head">
                <h3>By branch</h3>
                <span className="sub">Click a row to drill through to cases in that branch</span>
              </div>
              <div className="table-wrap" style={{ marginTop: 10 }}>
                <table className="queue-table">
                  <thead>
                    <tr>
                      <th>Branch</th>
                      <th className="r">Open cases</th>
                      <th className="r">Open overdue</th>
                      <th className="r">Confirmed collected</th>
                      <th className="r">Collection rate</th>
                      <th className="r">Resolution rate</th>
                    </tr>
                  </thead>
                  <tbody>
                    {summary.by_branch.map((row) => (
                      <tr key={row.branch_id} className="link" onClick={() => nav(row.drilldown.web_route)}>
                        <td className="cell-main" data-label="Branch">
                          {row.branch_name}
                        </td>
                        <td className="r num" data-label="Open cases">
                          {row.open_cases}
                        </td>
                        <td className="r num" data-label="Open overdue">
                          {formatInrFromPaise(row.open_overdue_paise)}
                        </td>
                        <td className="r num" data-label="Confirmed collected">
                          {formatInrFromPaise(row.confirmed_collected_paise)}
                        </td>
                        <td className="r num" data-label="Collection rate">
                          {formatPct(row.collection_rate)}
                        </td>
                        <td className="r num" data-label="Resolution rate">
                          {formatPct(row.resolution_rate)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {me?.role === 'EXEC' && summary.by_portfolio.length > 0 && (
            <section className="card" style={{ marginBottom: 16 }}>
              <div className="card-head">
                <h3>By portfolio</h3>
                <span className="sub">Click a portfolio to drill through to its cases</span>
              </div>
              <div className="table-wrap" style={{ marginTop: 10 }}>
                <table className="queue-table">
                  <thead>
                    <tr>
                      <th>Portfolio</th>
                      <th className="r">Open</th>
                      <th className="r">Open overdue</th>
                      <th className="r">Confirmed collected</th>
                      <th className="r">Collection rate</th>
                      <th className="r">Resolution rate</th>
                    </tr>
                  </thead>
                  <tbody>
                    {summary.by_portfolio.map((pf) => (
                      <tr key={pf.portfolio_id} className="link" onClick={() => nav(pf.drilldown.web_route)}>
                        <td data-label="Portfolio">
                          <div className="cell-main">{pf.portfolio_code}</div>
                          <div className="cell-sub">{pf.portfolio_name}</div>
                        </td>
                        <td className="r num" data-label="Open">
                          {pf.open_cases}
                        </td>
                        <td className="r num" data-label="Open overdue">
                          {formatInrFromPaise(pf.open_overdue_paise)}
                        </td>
                        <td className="r num" data-label="Confirmed collected">
                          {formatInrFromPaise(pf.confirmed_collected_paise)}
                        </td>
                        <td className="r num" data-label="Collection rate">
                          {formatPct(pf.collection_rate)}
                        </td>
                        <td className="r num" data-label="Resolution rate">
                          {formatPct(pf.resolution_rate)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          <div className="grid g-1-1">
            <section className="card">
              <div className="card-head">
                <div>
                  <h3>Agent performance (W13)</h3>
                  <span className="sub">
                    Fair score (weights v{summary.agent_performance.weights_version}) ·{' '}
                    <Link to="/agents" style={{ textDecoration: 'underline' }}>
                      Open full leaderboard
                    </Link>
                  </span>
                </div>
              </div>
              <div className="table-wrap" style={{ marginTop: 10 }}>
                <table className="queue-table">
                  <thead>
                    <tr>
                      <th>Agent</th>
                      <th>Rank</th>
                      <th className="r">Fair score</th>
                      <th className="r">Confirmed</th>
                    </tr>
                  </thead>
                  <tbody>
                    {summary.agent_performance.rows.map((ag) => (
                      <tr key={ag.agent_id} className="link" onClick={() => nav(`/agents?agent_id=${ag.agent_id}`)}>
                        <td data-label="Agent">
                          <div className="cell-main">{ag.agent_name}</div>
                          <div className="cell-sub">{ag.branch_name}</div>
                        </td>
                        <td data-label="Rank">
                          {ag.ranked ? (
                            <span className="badge b-brand num">{ag.rank_label}</span>
                          ) : (
                            <span className="badge b-neutral">{ag.rank_label}</span>
                          )}
                        </td>
                        <td className="r num" data-label="Fair score">
                          {ag.fair_score.toFixed(1)}
                        </td>
                        <td className="r num" data-label="Confirmed">
                          {formatInrFromPaise(ag.confirmed_amount_paise)}
                        </td>
                      </tr>
                    ))}
                    {summary.agent_performance.rows.length === 0 && (
                      <tr>
                        <td colSpan={4} className="muted">
                          No active agents in scope yet.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </section>

            <section className="card">
              <div className="card-head">
                <div>
                  <h3>Today&apos;s agent check-ins</h3>
                  <span className="sub">Latest verified check-in time per active field agent today (R12-BR1)</span>
                </div>
              </div>
              <div className="table-wrap" style={{ marginTop: 10 }}>
                <table className="queue-table">
                  <thead>
                    <tr>
                      <th>Agent</th>
                      <th>Branch</th>
                      <th className="r">Visits today</th>
                      <th className="r">Last check-in (IST)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {summary.today.last_checkins.map((chk) => (
                      <tr
                        key={chk.agent_id}
                        className="link"
                        onClick={() => openToday('visits')}
                      >
                        <td className="cell-main" data-label="Agent">
                          {chk.agent_name}
                        </td>
                        <td className="muted" data-label="Branch">
                          {chk.branch_name ?? '—'}
                        </td>
                        <td className="r num" data-label="Visits today">
                          {chk.visits_today}
                        </td>
                        <td className="r num" data-label="Last check-in" style={{ fontSize: 12.5 }}>
                          {formatIstDateTime(chk.last_checkin_at)}
                        </td>
                      </tr>
                    ))}
                    {summary.today.last_checkins.length === 0 && (
                      <tr>
                        <td colSpan={4} className="muted">
                          No verified check-ins today yet.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </section>
          </div>

          {todayList && (
            <TodayModal
              kind={todayList}
              asOf={summary.as_of}
              pins={livePins}
              logRoute={summary.today.drilldown[todayList].web_route}
              onClose={() => setTodayList(null)}
            />
          )}

          <p className="footnote">
            Metrics refresh automatically every 5 minutes; live check-ins, calls, and confirmed payments stream via SSE
            (O49). Period: {formatShortDate(summary.period.from)} to {formatShortDate(summary.period.to)}.
          </p>
        </>
      )}
    </div>
  )
}

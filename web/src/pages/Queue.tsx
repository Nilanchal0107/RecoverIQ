import { useCallback, useEffect, useMemo, useState } from 'react'
import { useNavigate, useOutletContext, useSearchParams } from 'react-router-dom'
import { RefreshCw, Search } from 'lucide-react'
import {
  getOrgUnits,
  listCases,
  type AssetTag,
  type CaseSummary,
  type CaseTrack,
  type Me,
  type OrgTree,
  type ScoreBand,
  type ScoreLanguage,
} from '../api'
import { BucketBadge, DefaultFlagBadge, ScoreBadge, StatusBadge, TrackBadge } from '../components/ui'
import { formatErrorMessage, formatInrFromPaise } from '../lib/format'

type TrackFilter = 'ALL' | CaseTrack

export default function Queue() {
  const nav = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const me = useOutletContext<Me | undefined>()
  const [tree, setTree] = useState<OrgTree>()
  const [items, setItems] = useState<CaseSummary[]>([])
  const [nextCursor, setNextCursor] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState('')

  const [track, setTrack] = useState<TrackFilter>(() => (searchParams.get('track') as TrackFilter) || 'ALL')
  const [band, setBand] = useState<'ALL' | ScoreBand>(() => (searchParams.get('band') as 'ALL' | ScoreBand) || 'ALL')
  const [bucket, setBucket] = useState<'ALL' | AssetTag>(() => (searchParams.get('asset_tag') as 'ALL' | AssetTag) || 'ALL')
  const [status, setStatus] = useState<string>(() => searchParams.get('status') || 'ALL')
  const [branchId, setBranchId] = useState<string>(() => searchParams.get('branch_id') || 'ALL')
  const [regionId, setRegionId] = useState<string>(() => searchParams.get('region_id') || 'ALL')
  const [portfolioId, setPortfolioId] = useState<string>(() => searchParams.get('portfolio_id') || 'ALL')
  const [q, setQ] = useState(() => searchParams.get('q') || '')
  const [language, setLanguage] = useState<ScoreLanguage>('en')

  useEffect(() => {
    const trackParam = (searchParams.get('track') as TrackFilter) || 'ALL'
    const bandParam = (searchParams.get('band') as 'ALL' | ScoreBand) || 'ALL'
    const bucketParam = (searchParams.get('asset_tag') as 'ALL' | AssetTag) || 'ALL'
    const statusParam = searchParams.get('status') || 'ALL'
    const branchParam = searchParams.get('branch_id') || 'ALL'
    const regionParam = searchParams.get('region_id') || 'ALL'
    const portfolioParam = searchParams.get('portfolio_id') || 'ALL'
    const queryParam = searchParams.get('q') || ''
    setTrack(trackParam)
    setBand(bandParam)
    setBucket(bucketParam)
    setStatus(statusParam)
    setBranchId(branchParam)
    setRegionId(regionParam)
    setPortfolioId(portfolioParam)
    setQ(queryParam)
  }, [searchParams])

  useEffect(() => {
    if (!me?.permissions.includes('O42')) return
    getOrgUnits()
      .then(setTree)
      .catch(() => undefined)
  }, [me])

  const branches = useMemo(() => tree?.regions.flatMap((r) => r.branches) ?? [], [tree])

  const buildFilters = useCallback(
    (cursor?: string | null) => ({
      track: track === 'ALL' ? undefined : track,
      band: band === 'ALL' ? undefined : band,
      asset_tag: bucket === 'ALL' ? undefined : bucket,
      status: status === 'ALL' ? undefined : status,
      branch_id: branchId === 'ALL' ? undefined : branchId,
      region_id: regionId === 'ALL' ? undefined : regionId,
      portfolio_id: portfolioId === 'ALL' ? undefined : portfolioId,
      q: q.trim() || undefined,
      limit: '50',
      cursor: cursor ?? undefined,
    }),
    [track, band, bucket, status, branchId, regionId, portfolioId, q],
  )

  const load = useCallback(
    async (cursor: string | null = null) => {
      setError('')
      if (cursor) setLoadingMore(true)
      else setLoading(true)
      try {
        const res = await listCases(buildFilters(cursor), language)
        setItems((prev) => (cursor ? [...prev, ...res.items] : res.items))
        setNextCursor(res.next_cursor)
      } catch (err) {
        setError(formatErrorMessage(err, 'Could not load the case queue.'))
      } finally {
        setLoading(false)
        setLoadingMore(false)
      }
    },
    [buildFilters, language],
  )

  useEffect(() => {
    void load(null)
  }, [load])

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Case queue</h1>
          <p>
            Ordered by priority score, days past due, and overdue amount. Paid and closed cases leave the queue.
          </p>
        </div>
        <div className="btn-row">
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
          <button className="btn" onClick={() => void load(null)} disabled={loading}>
            <RefreshCw size={15} />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="callout bad" role="alert" style={{ marginBottom: 16 }}>
          <div>{error}</div>
        </div>
      )}

      <div className="card">
        <div className="toolbar">
          <div className="seg" role="group" aria-label="Track filter">
            {(['ALL', 'FIELD', 'DIGITAL', 'UNROUTED'] as TrackFilter[]).map((v) => (
              <button key={v} className={track === v ? 'on' : ''} onClick={() => setTrack(v)}>
                {v === 'ALL' ? 'All' : v === 'FIELD' ? 'Field' : v === 'DIGITAL' ? 'Digital' : 'Unrouted'}
              </button>
            ))}
          </div>
          <select
            className="select"
            aria-label="Band"
            value={band}
            onChange={(e) => setBand(e.target.value as 'ALL' | ScoreBand)}
          >
            <option value="ALL">All bands</option>
            <option value="HIGH">High (≥ 70)</option>
            <option value="MEDIUM">Medium (40–69)</option>
            <option value="LOW">Low (&lt; 40)</option>
          </select>
          <select
            className="select"
            aria-label="Bucket"
            value={bucket}
            onChange={(e) => setBucket(e.target.value as 'ALL' | AssetTag)}
          >
            <option value="ALL">All buckets</option>
            <option value="SMA_0">SMA-0</option>
            <option value="SMA_1">SMA-1</option>
            <option value="SMA_2">SMA-2</option>
            <option value="NPA">NPA</option>
            <option value="STANDARD">Standard</option>
          </select>
          <select
            className="select"
            aria-label="Status"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="ALL">All open statuses</option>
            <option value="OPEN">Open</option>
            <option value="IN_PROGRESS">In progress</option>
            <option value="PTP">Promised</option>
            <option value="DISPUTED">Disputed</option>
          </select>
          {branches.length > 1 && (
            <select
              className="select"
              aria-label="Branch"
              value={branchId}
              onChange={(e) => setBranchId(e.target.value)}
            >
              <option value="ALL">All branches</option>
              {branches.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.name}
                </option>
              ))}
            </select>
          )}
          <label className="queue-search">
            <Search size={14} />
            <input
              placeholder="Borrower or last 4"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </label>
          {(regionId !== 'ALL' || portfolioId !== 'ALL') && (
            <button
              type="button"
              className="btn sm"
              onClick={() => {
                setRegionId('ALL')
                setPortfolioId('ALL')
                const next = new URLSearchParams(searchParams)
                next.delete('region_id')
                next.delete('portfolio_id')
                setSearchParams(next)
              }}
            >
              Clear scope slice
            </button>
          )}
          <span className="muted num" style={{ marginLeft: 'auto', fontSize: 12.5 }}>
            {loading ? 'Loading…' : `${items.length} open ${items.length === 1 ? 'case' : 'cases'}`}
          </span>
        </div>

        <div className="table-wrap">
          <table className="queue-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Borrower</th>
                <th>Score</th>
                <th>Top reason</th>
                <th>Bucket</th>
                <th className="r">Overdue</th>
                <th>Track</th>
                <th>Status</th>
                <th>Agent</th>
              </tr>
            </thead>
            <tbody>
              {items.map((c, idx) => (
                <tr key={c.id} className="link" onClick={() => nav(`/cases/${c.id}`)}>
                  <td className="muted num" data-label="#">
                    {idx + 1}
                  </td>
                  <td data-label="Borrower">
                    <div className="cell-main" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                      <span>{c.borrower.name ?? '—'}</span>
                      {c.default_flag && <DefaultFlagBadge />}
                    </div>
                    <div className="cell-sub mono">
                      ••••{c.loan_account_last4} · {c.portfolio_code}
                      {c.branch_name ? ` · ${c.branch_name}` : ''}
                    </div>
                  </td>
                  <td data-label="Score">
                    {c.score ? (
                      <ScoreBadge value={c.score.value} band={c.score.band} source={c.score.source} />
                    ) : (
                      <span className="muted">Unscored</span>
                    )}
                  </td>
                  <td data-label="Top reason" style={{ maxWidth: 280 }}>
                    <div style={{ fontSize: 13 }}>{c.score?.first_reason ?? '—'}</div>
                  </td>
                  <td data-label="Bucket">
                    <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                      <BucketBadge b={c.asset_tag} />
                      <span className="cell-sub num">{c.dpd} d</span>
                    </div>
                  </td>
                  <td className="r num" data-label="Overdue">
                    {formatInrFromPaise(c.overdue_amount)}
                  </td>
                  <td data-label="Track">
                    <TrackBadge track={c.track} />
                  </td>
                  <td data-label="Status">
                    <StatusBadge s={c.status} />
                  </td>
                  <td data-label="Agent">
                    {c.agent ? <span>{c.agent.name}</span> : <span className="muted">—</span>}
                  </td>
                </tr>
              ))}
              {!loading && items.length === 0 && (
                <tr>
                  <td colSpan={9} className="muted">
                    No open cases match these filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div
          className="toolbar"
          style={{ borderTop: '1px solid var(--line)', borderBottom: 0, justifyContent: 'space-between' }}
        >
          <span className="muted num" style={{ fontSize: 12.5 }}>
            Showing {items.length} ranked {items.length === 1 ? 'case' : 'cases'}
          </span>
          {nextCursor && (
            <button className="btn sm" disabled={loadingMore} onClick={() => void load(nextCursor)}>
              {loadingMore ? 'Loading…' : 'Load more'}
            </button>
          )}
        </div>
      </div>

      <p className="footnote">
        Scores reflect behavioural inputs only; location and identity fields are never used (R02-BR3). Demo data is
        synthetic.
      </p>
    </div>
  )
}

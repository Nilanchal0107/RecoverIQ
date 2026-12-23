import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useOutletContext } from 'react-router-dom'
import { getSentiment, runSentiment, type Me, type SentimentArea, type SentimentView } from '../api'
import { demoSentiment } from '../data/demo'
import { formatErrorMessage, formatIstDateTime } from '../lib/format'
import { OSM_TILE_SIZE, buildOsmTiles, fitViewport, projectWorldPx } from '../lib/osm'

const VIEW_HEIGHT = 360
// Design System › Chart colours: the sentiment diverging scale; "too few" is a lighter grey with a dashed outline.
const NEGATIVE = '#D55E00'
const NEUTRAL = '#8a8f8c'
const POSITIVE = '#0072B2'
const TOO_FEW = '#d9dcda'

const pct = (x: number | null) => (x === null ? '—' : `${Math.round(x * 100)}%`)
const reasonLabel = (code: string) => code.charAt(0) + code.slice(1).toLowerCase().replace(/_/g, ' ')

function areaColour(a: SentimentArea): string {
  return a.band === 'NEGATIVE' ? NEGATIVE : a.band === 'POSITIVE' ? POSITIVE : a.band ? NEUTRAL : TOO_FEW
}

/** Areas as circles on OSM tiles, one per city or state (no boundary data in the prototype, R19 §11). */
function SentimentMap({
  areas,
  selected,
  onSelect,
}: {
  areas: SentimentArea[]
  selected: string | null
  onSelect: (key: string) => void
}) {
  const ref = useRef<HTMLDivElement | null>(null)
  const [width, setWidth] = useState(640)
  const [tilesHidden, setTilesHidden] = useState(false)

  useEffect(() => {
    const el = ref.current
    if (!el || typeof ResizeObserver === 'undefined') return
    const observer = new ResizeObserver(() => setWidth(Math.max(260, Math.round(el.getBoundingClientRect().width))))
    observer.observe(el)
    return () => observer.disconnect()
  }, [])

  const scene = useMemo(() => {
    const placed = areas.filter((a): a is SentimentArea & { lat: number; lng: number } => a.lat !== null && a.lng !== null)
    const { center, zoom } = fitViewport(placed, width, VIEW_HEIGHT)
    const { tiles, originX, originY } = buildOsmTiles(center, zoom, width, VIEW_HEIGHT)
    const maxN = Math.max(1, ...placed.map((a) => a.n))
    return {
      tiles,
      circles: placed.map((a) => {
        const w = projectWorldPx(a.lat, a.lng, zoom)
        return { ...a, left: w.x - originX, top: w.y - originY, size: 26 + Math.round(22 * Math.sqrt(a.n / maxN)) }
      }),
    }
  }, [areas, width])

  return (
    <div ref={ref} className="map" style={{ height: VIEW_HEIGHT, background: '#e9edea', position: 'relative' }}>
      {!tilesHidden &&
        scene.tiles.map((t) => (
          <img
            key={t.key}
            src={t.url}
            alt=""
            width={OSM_TILE_SIZE}
            height={OSM_TILE_SIZE}
            loading="lazy"
            referrerPolicy="origin"
            onError={() => setTilesHidden(true)}
            style={{ position: 'absolute', left: t.left, top: t.top, pointerEvents: 'none', userSelect: 'none' }}
          />
        ))}
      {scene.circles.map((c) => (
        <button
          key={c.key}
          type="button"
          onClick={() => onSelect(c.key)}
          aria-pressed={selected === c.key}
          aria-label={
            c.too_few
              ? `${c.key}: n = ${c.n}, too few to show`
              : `${c.key}: n = ${c.n}, ${pct(c.share_negative)} negative. Show reasons`
          }
          style={{
            position: 'absolute',
            left: c.left - c.size / 2,
            top: c.top - c.size / 2,
            width: c.size,
            height: c.size,
            borderRadius: '50%',
            background: areaColour(c),
            opacity: 0.85,
            border: c.too_few ? '2px dashed #6b706d' : selected === c.key ? '3px solid #1f2421' : '2px solid #fff',
            color: c.too_few ? '#3a3f3c' : '#fff',
            fontSize: 11,
            fontWeight: 700,
            cursor: 'pointer',
          }}
        >
          {c.n}
          <span
            style={{
              position: 'absolute',
              top: c.size + 2,
              left: '50%',
              transform: 'translateX(-50%)',
              whiteSpace: 'nowrap',
              color: '#1f2421',
              background: 'rgba(255,255,255,0.88)',
              padding: '0 4px',
              borderRadius: 3,
              fontWeight: 500,
            }}
          >
            {c.key}
            {c.too_few ? ' · too few to show' : ''}
          </span>
        </button>
      ))}
      <div className="map-legend">
        <span>
          <span className="dot" style={{ color: NEGATIVE }} /> Negative
        </span>{' '}
        <span>
          <span className="dot" style={{ color: NEUTRAL }} /> Neutral
        </span>{' '}
        <span>
          <span className="dot" style={{ color: POSITIVE }} /> Positive
        </span>{' '}
        <span>
          <span className="dot" style={{ color: TOO_FEW }} /> Too few to show (n &lt; 10)
        </span>
      </div>
      <div className="map-credit" style={{ background: 'rgba(255,255,255,0.88)', padding: '1px 5px', borderRadius: 4 }}>
        <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">
          © OpenStreetMap contributors
        </a>
      </div>
    </div>
  )
}

/** W12 Sentiment map and watch-list (O22, O78; R19-BR3 – BR6). It informs; it never changes a score or a cadence. */
export default function Sentiment() {
  const me = useOutletContext<Me | undefined>()
  const canRun = !!me?.permissions.includes('O78') && !!me?.lender?.demo_mode
  const [level, setLevel] = useState<'STATE' | 'CITY'>('CITY')
  const [loaded, setLoaded] = useState<SentimentView>()
  const [selected, setSelected] = useState<string | null>(null)
  const [error, setError] = useState('')
  const [status, setStatus] = useState('')
  const [running, setRunning] = useState(false)

  const load = useCallback(async () => {
    setError('')
    try {
      setLoaded(await getSentiment(level))
    } catch (err) {
      setError(formatErrorMessage(err, 'Could not load sentiment.'))
    }
  }, [level])

  useEffect(() => {
    setSelected(null)
    void load()
  }, [load])

  const runNow = async () => {
    setRunning(true)
    setStatus('')
    try {
      const r = await runSentiment()
      setStatus(
        r.ran
          ? `Batch done: ${r.new_signals ?? 0} new signals.`
          : 'Not run: speech-to-text is running. Try again in a few minutes.',
      )
      await load()
    } catch (err) {
      setError(formatErrorMessage(err, 'Could not run the sentiment batch.'))
    } finally {
      setRunning(false)
    }
  }

  const demo = !!me?.lender?.demo_mode
  const simulatedNow = me?.lender?.simulated_now
  const view = useMemo(
    () => (demo ? demoSentiment(level, simulatedNow ?? new Date().toISOString()) : loaded),
    [demo, simulatedNow, level, loaded],
  )
  const area = view?.areas.find((a) => a.key === selected) ?? (demo ? view?.areas[0] : undefined)

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Borrower sentiment</h1>
          <p>
            Share of borrowers by mood over the last 90 days, by {level === 'STATE' ? 'state' : 'city'}. It informs the
            approach; it never changes a risk score or how often anyone is contacted.
          </p>
        </div>
        <div className="btn-row" style={{ alignItems: 'center' }}>
          {view?.is_synthetic && <span className="demo-tag">Demo data</span>}
          {view?.scored_by_rules && (
            <span className="badge" title="The sentiment model is not available; keyword rules scored the text.">
              Scored by rules
            </span>
          )}
          {canRun && (
            <button type="button" className="btn" disabled={running} onClick={() => void runNow()}>
              {running ? 'Running…' : 'Run sentiment now'}
            </button>
          )}
        </div>
      </div>

      {status && (
        <div className="callout ok" role="status" style={{ marginBottom: 16 }}>
          {status}
        </div>
      )}
      {error && (
        <div className="callout bad" role="alert" style={{ marginBottom: 16 }}>
          {error}
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 2fr) minmax(260px, 1fr)', gap: 16 }}>
        <div className="card">
          <div className="toolbar">
            <div className="seg" role="group" aria-label="Map level">
              {(['STATE', 'CITY'] as const).map((l) => (
                <button key={l} type="button" className={level === l ? 'on' : ''} onClick={() => setLevel(l)}>
                  {l === 'STATE' ? 'States' : 'Cities'}
                </button>
              ))}
            </div>
            {view && (
              <span className="muted num" style={{ marginLeft: 'auto', fontSize: 12.5 }}>
                As of {formatIstDateTime(view.as_of)} IST
              </span>
            )}
          </div>
          <SentimentMap areas={view?.areas ?? []} selected={area?.key ?? null} onSelect={setSelected} />
          <div className="table-wrap">
            <table className="queue-table">
              <thead>
                <tr>
                  <th>{level === 'STATE' ? 'State' : 'City'}</th>
                  <th className="r">n</th>
                  <th className="r">Negative</th>
                  <th className="r">Neutral</th>
                  <th className="r">Positive</th>
                  <th className="r">Mean</th>
                </tr>
              </thead>
              <tbody>
                {view && view.areas.length === 0 && (
                  <tr>
                    <td colSpan={6} className="muted">
                      No borrower has a sentiment signal in the last 90 days.
                    </td>
                  </tr>
                )}
                {view?.areas.map((a) => (
                  <tr key={a.key} onClick={() => setSelected(a.key)} style={{ cursor: 'pointer' }}>
                    <td>{a.key}</td>
                    <td className="r num">{a.n}</td>
                    {a.too_few ? (
                      <td colSpan={4} className="r muted">
                        Too few to show
                      </td>
                    ) : (
                      <>
                        <td className="r num">{pct(a.share_negative)}</td>
                        <td className="r num">{pct(a.share_neutral)}</td>
                        <td className="r num">{pct(a.share_positive)}</td>
                        <td className="r num">{a.mean?.toFixed(2)}</td>
                      </>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div style={{ display: 'grid', gap: 16, alignContent: 'start' }}>
          <div className="card">
            <div className="card-head">
              <h3>{area ? area.key : 'Area detail'}</h3>
              {area && <span className="sub num">n = {area.n}</span>}
            </div>
            <div className="card-body">
              {!area && <p className="muted">Select an area on the map or in the table.</p>}
              {area?.too_few && <p className="muted">Too few borrowers to show (fewer than 10).</p>}
              {area && !area.too_few && (
                <>
                  <p className="num">
                    {pct(area.share_negative)} negative · {pct(area.share_neutral)} neutral ·{' '}
                    {pct(area.share_positive)} positive
                  </p>
                  <div className="side-label" style={{ padding: 0 }}>
                    Top reasons among Negative borrowers
                  </div>
                  {area.top_reasons.length ? (
                    <ol style={{ margin: '6px 0 0', paddingLeft: 18 }}>
                      {area.top_reasons.map((r) => (
                        <li key={r}>{reasonLabel(r)}</li>
                      ))}
                    </ol>
                  ) : (
                    <p className="muted">No outcome codes recorded.</p>
                  )}
                </>
              )}
            </div>
          </div>

          {(me?.role === 'L1' || me?.role === 'EXEC') && (
            <div className="card">
              <div className="card-head">
                <h3>Watch-list</h3>
                <span className="sub">Negative share up 10 points or more in 30 days</span>
              </div>
              <div className="card-body">
                {view && view.watch_list.length === 0 && <p className="muted">No area on the watch-list.</p>}
                {view?.watch_list.map((w) => (
                  <div key={w.key} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0' }}>
                    <span>{w.key}</span>
                    <span className="num">
                      {pct(w.previous_share_negative)} → {pct(w.share_negative)} (+{Math.round(w.rise * 100)} pts)
                    </span>
                  </div>
                ))}
                {view && view.watch_list.length > 0 && (
                  <p className="muted" style={{ marginTop: 8 }}>
                    Open the <Link to="/queue">case list</Link>, or raise a threshold change on the rules page.
                  </p>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
      <p className="footnote">Demo data is synthetic. Sentiment is never a score input (R19-BR4).</p>
    </div>
  )
}

import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Check } from 'lucide-react'
import type { DashboardBranchCount, DashboardLivePin } from '../api'
import { formatIstDateTime } from '../lib/format'
import { OSM_TILE_SIZE, OsmPoint, buildOsmTiles, projectWorldPx } from '../lib/osm'

const DEFAULT_WIDTH = 640
const VIEW_HEIGHT = 320

function fitViewport(points: OsmPoint[], viewWidth: number): { center: OsmPoint; zoom: number } {
  if (!points.length) return { center: { lat: 19.7515, lng: 75.7139 }, zoom: 5 }
  const minLat = Math.min(...points.map((p) => p.lat))
  const maxLat = Math.max(...points.map((p) => p.lat))
  const minLng = Math.min(...points.map((p) => p.lng))
  const maxLng = Math.max(...points.map((p) => p.lng))
  const center = { lat: (minLat + maxLat) / 2, lng: (minLng + maxLng) / 2 }
  if (points.length === 1 || (Math.abs(maxLat - minLat) < 0.001 && Math.abs(maxLng - minLng) < 0.001)) {
    return { center, zoom: 13 }
  }
  for (let z = 14; z >= 4; z -= 1) {
    const p1 = projectWorldPx(maxLat, minLng, z)
    const p2 = projectWorldPx(minLat, maxLng, z)
    if (Math.abs(p2.x - p1.x) <= viewWidth * 0.72 && Math.abs(p2.y - p1.y) <= VIEW_HEIGHT * 0.68) {
      return { center, zoom: z }
    }
  }
  return { center, zoom: 4 }
}

/**
 * OpenStreetMap live field map for W02 (`Design System` §5, `R12-BR2`, `R12-BR3`, `R12-BR4`).
 * Renders verified masked check-in pins for L2/L1, or clickable branch pin-count clusters only for EXEC.
 */
export default function DashboardMap({
  mode,
  pins,
  branchCounts,
}: {
  mode: 'PINS' | 'BRANCH_COUNTS'
  pins: DashboardLivePin[]
  branchCounts: DashboardBranchCount[]
}) {
  const nav = useNavigate()
  const [tilesHidden, setTilesHidden] = useState(false)
  const [viewWidth, setViewWidth] = useState(DEFAULT_WIDTH)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const containerRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    const el = containerRef.current
    if (!el) return
    const update = () => {
      const next = Math.max(260, Math.round(el.getBoundingClientRect().width))
      if (next > 0) setViewWidth(next)
    }
    update()
    if (typeof ResizeObserver === 'undefined') return
    const observer = new ResizeObserver(update)
    observer.observe(el)
    return () => observer.disconnect()
  }, [])

  const scene = useMemo(() => {
    const rawPoints: OsmPoint[] =
      mode === 'PINS'
        ? pins.map((p) => ({ lat: p.lat, lng: p.lng }))
        : branchCounts
            .filter((b): b is DashboardBranchCount & { lat: number; lng: number } => b.lat !== null && b.lng !== null)
            .map((b) => ({ lat: b.lat, lng: b.lng }))

    const { center, zoom } = fitViewport(rawPoints, viewWidth)
    const { tiles, originX, originY } = buildOsmTiles(center, zoom, viewWidth, VIEW_HEIGHT)
    const toView = (pt: OsmPoint) => {
      const world = projectWorldPx(pt.lat, pt.lng, zoom)
      return { left: world.x - originX, top: world.y - originY }
    }

    return {
      tiles,
      hasPoints: rawPoints.length > 0,
      pins: pins.map((pin) => ({ ...pin, ...toView(pin) })),
      clusters: branchCounts
        .filter((b): b is DashboardBranchCount & { lat: number; lng: number } => b.lat !== null && b.lng !== null)
        .map((b) => ({ ...b, ...toView(b) })),
    }
  }, [mode, pins, branchCounts, viewWidth])

  const selectedPin = mode === 'PINS' ? pins.find((p) => p.visit_id === selectedId) : undefined

  return (
    <div
      ref={containerRef}
      className="map"
      style={{ height: VIEW_HEIGHT, background: '#e9edea', position: 'relative' }}
    >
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
            style={{
              position: 'absolute',
              left: t.left,
              top: t.top,
              width: OSM_TILE_SIZE,
              height: OSM_TILE_SIZE,
              userSelect: 'none',
              pointerEvents: 'none',
            }}
          />
        ))}

      {!scene.hasPoints && (
        <div style={{ position: 'absolute', inset: 0, display: 'grid', placeItems: 'center', pointerEvents: 'none' }}>
          <span
            className="muted"
            style={{
              background: 'rgba(255,255,255,0.9)',
              padding: '6px 12px',
              borderRadius: 6,
              border: '1px solid var(--line)',
            }}
          >
            {mode === 'PINS' ? 'No verified GPS check-ins recorded today yet.' : 'No branch coordinates loaded yet.'}
          </span>
        </div>
      )}

      {mode === 'PINS' &&
        scene.pins.map((pin) => (
          <button
            key={pin.visit_id}
            type="button"
            className="pin"
            onClick={() => setSelectedId(selectedId === pin.visit_id ? null : pin.visit_id)}
            aria-label={`Inspect check-in by ${pin.agent_name} on loan ${pin.loan_account_last4}`}
            style={{ left: pin.left, top: pin.top, background: 'none', border: 0, padding: 0 }}
          >
            <span style={{ background: 'var(--ok)', color: '#fff' }}>
              <Check size={11} strokeWidth={3} />
            </span>
            <label>{pin.agent_name.replace(' (synthetic)', '')}</label>
          </button>
        ))}

      {mode === 'BRANCH_COUNTS' &&
        scene.clusters.map((cluster) => (
          <button
            key={cluster.branch_id}
            type="button"
            className="pin"
            onClick={() => nav(`/queue?branch_id=${cluster.branch_id}`)}
            aria-label={`View cases in ${cluster.branch_name}: ${cluster.visits_today} verified check-ins today`}
            style={{ left: cluster.left, top: cluster.top, background: 'none', border: 0, padding: 0 }}
          >
            <span
              className="num"
              style={{
                width: 28,
                height: 28,
                fontSize: 12,
                fontWeight: 700,
                color: '#fff',
                background: cluster.visits_today > 0 ? 'var(--brand)' : 'var(--ink-3)',
              }}
            >
              {cluster.visits_today}
            </span>
            <label>
              {cluster.branch_name} ({cluster.visits_today})
            </label>
          </button>
        ))}

      {selectedPin && (
        <div
          style={{
            position: 'absolute',
            left: 12,
            top: 12,
            maxWidth: 280,
            background: '#fff',
            border: '1px solid var(--line-strong)',
            borderRadius: 8,
            padding: '8px 10px',
            boxShadow: 'var(--shadow)',
            fontSize: 12.5,
            zIndex: 3,
          }}
        >
          <div style={{ fontWeight: 600 }}>
            {selectedPin.agent_name}
            {selectedPin.branch_name ? ` · ${selectedPin.branch_name}` : ''}
          </div>
          <div className="muted">
            {selectedPin.borrower_masked ?? 'Borrower'} · ••••{selectedPin.loan_account_last4} ({selectedPin.pincode})
          </div>
          <div className="muted" style={{ marginBottom: 6 }}>
            {formatIstDateTime(selectedPin.at)} IST · Verified check-in
          </div>
          <div className="btn-row">
            <button type="button" className="btn sm" onClick={() => nav(`/cases/${selectedPin.case_id}`)}>
              Open case
            </button>
            <button type="button" className="btn sm" onClick={() => setSelectedId(null)}>
              Close popup
            </button>
          </div>
        </div>
      )}

      <div className="map-legend">
        {mode === 'PINS' ? (
          <span>
            <Check size={12} style={{ color: 'var(--ok)', verticalAlign: 'middle' }} /> Verified check-in
          </span>
        ) : (
          <span>
            <span className="dot" style={{ color: 'var(--brand)' }} /> Branch check-ins today (click to open cases)
          </span>
        )}
      </div>

      <div className="map-credit" style={{ background: 'rgba(255,255,255,0.88)', padding: '1px 5px', borderRadius: 4 }}>
        <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">
          © OpenStreetMap contributors
        </a>
      </div>
    </div>
  )
}

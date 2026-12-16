import { useEffect, useMemo, useRef, useState } from 'react'

type Point = { lat: number; lng: number }

const TILE_SIZE = 256
const DEFAULT_WIDTH = 440
const VIEW_HEIGHT = 220

function projectWorldPx(lat: number, lng: number, zoom: number): { x: number; y: number } {
  const clampedLat = Math.max(-85.05112878, Math.min(85.05112878, lat))
  const scale = TILE_SIZE * 2 ** zoom
  const x = ((lng + 180) / 360) * scale
  const sinLat = Math.sin((clampedLat * Math.PI) / 180)
  const y = (0.5 - Math.log((1 + sinLat) / (1 - sinLat)) / (4 * Math.PI)) * scale
  return { x, y }
}

function chooseZoom(visit: Point | null, centroid: Point | null, viewWidth: number): number {
  if (!visit || !centroid) return 15
  for (let z = 16; z >= 8; z -= 1) {
    const p1 = projectWorldPx(visit.lat, visit.lng, z)
    const p2 = projectWorldPx(centroid.lat, centroid.lng, z)
    if (Math.abs(p1.x - p2.x) <= viewWidth * 0.68 && Math.abs(p1.y - p2.y) <= VIEW_HEIGHT * 0.62) {
      return z
    }
  }
  return 8
}

/**
 * Interactive-free OpenStreetMap tile preview for W09 (`Integration - Maps and Distance` §5, §7, §8; `R06-BR9`).
 * Shows check-in pin, accuracy circle, borrower pin-code centroid, and legal OSM attribution; falls back cleanly
 * if tiles are blocked.
 */
export default function VisitPinMap({
  lat,
  lng,
  accuracyM,
  centroid,
  pincode,
  flagged,
}: {
  lat: number | null
  lng: number | null
  accuracyM: number | null
  centroid: Point | null
  pincode: string
  flagged: boolean
}) {
  const [tilesHidden, setTilesHidden] = useState(false)
  const [viewWidth, setViewWidth] = useState(DEFAULT_WIDTH)
  const containerRef = useRef<HTMLDivElement | null>(null)
  const centroidLat = centroid?.lat ?? null
  const centroidLng = centroid?.lng ?? null

  useEffect(() => {
    const el = containerRef.current
    if (!el) return
    const update = () => {
      const next = Math.max(200, Math.round(el.getBoundingClientRect().width))
      if (next > 0) setViewWidth(next)
    }
    update()
    if (typeof ResizeObserver === 'undefined') return
    const observer = new ResizeObserver(update)
    observer.observe(el)
    return () => observer.disconnect()
  }, [])

  const scene = useMemo(() => {
    const visitPoint = lat !== null && lng !== null ? { lat, lng } : null
    const centroidPoint = centroidLat !== null && centroidLng !== null ? { lat: centroidLat, lng: centroidLng } : null
    const center =
      visitPoint && centroidPoint
        ? { lat: (visitPoint.lat + centroidPoint.lat) / 2, lng: (visitPoint.lng + centroidPoint.lng) / 2 }
        : visitPoint ?? centroidPoint
    if (!center) return null

    const zoom = chooseZoom(visitPoint, centroidPoint, viewWidth)
    const maxTile = 2 ** zoom
    const centerPx = projectWorldPx(center.lat, center.lng, zoom)
    const originX = centerPx.x - viewWidth / 2
    const originY = centerPx.y - VIEW_HEIGHT / 2

    const startTx = Math.floor(originX / TILE_SIZE)
    const endTx = Math.floor((originX + viewWidth) / TILE_SIZE)
    const startTy = Math.floor(originY / TILE_SIZE)
    const endTy = Math.floor((originY + VIEW_HEIGHT) / TILE_SIZE)
    const tiles: { key: string; url: string; left: number; top: number }[] = []
    for (let tx = startTx; tx <= endTx; tx += 1) {
      for (let ty = startTy; ty <= endTy; ty += 1) {
        if (ty < 0 || ty >= maxTile) continue
        const wrappedX = ((tx % maxTile) + maxTile) % maxTile
        tiles.push({
          key: `${zoom}-${tx}-${ty}`,
          url: `https://tile.openstreetmap.org/${zoom}/${wrappedX}/${ty}.png`,
          left: tx * TILE_SIZE - originX,
          top: ty * TILE_SIZE - originY,
        })
      }
    }

    const toView = (p: Point) => {
      const world = projectWorldPx(p.lat, p.lng, zoom)
      return { x: world.x - originX, y: world.y - originY }
    }
    const visitXy = visitPoint ? toView(visitPoint) : null
    const centroidXy = centroidPoint ? toView(centroidPoint) : null
    const metersPerPx =
      (156543.03392 * Math.cos((center.lat * Math.PI) / 180)) / 2 ** zoom
    const radiusPx =
      accuracyM !== null && accuracyM > 0
        ? Math.min(80, Math.max(8, accuracyM / metersPerPx))
        : 0

    return { tiles, visitXy, centroidXy, radiusPx }
  }, [lat, lng, centroidLat, centroidLng, accuracyM, viewWidth])

  if (!scene) {
    return (
      <div className="map" style={{ height: 180, display: 'grid', placeItems: 'center', borderRadius: 7, border: '1px solid var(--line)' }}>
        <span className="muted">No GPS fix or pin-code coordinates ({pincode})</span>
      </div>
    )
  }

  return (
    <div
      ref={containerRef}
      className="map"
      style={{
        height: VIEW_HEIGHT,
        borderRadius: 7,
        border: '1px solid var(--line)',
        background: '#e9edea',
      }}
    >
      {!tilesHidden &&
        scene.tiles.map((t) => (
          <img
            key={t.key}
            src={t.url}
            alt=""
            width={TILE_SIZE}
            height={TILE_SIZE}
            loading="lazy"
            referrerPolicy="origin"
            onError={() => setTilesHidden(true)}
            style={{
              position: 'absolute',
              left: t.left,
              top: t.top,
              width: TILE_SIZE,
              height: TILE_SIZE,
              userSelect: 'none',
              pointerEvents: 'none',
            }}
          />
        ))}

      <svg viewBox={`0 0 ${viewWidth} ${VIEW_HEIGHT}`}>
        {scene.visitXy && scene.centroidXy && (
          <line
            x1={scene.centroidXy.x}
            y1={scene.centroidXy.y}
            x2={scene.visitXy.x}
            y2={scene.visitXy.y}
            stroke="#4a4f4d"
            strokeWidth={1.6}
            strokeDasharray="4 3"
          />
        )}

        {scene.centroidXy && (
          <g transform={`translate(${scene.centroidXy.x}, ${scene.centroidXy.y})`}>
            <polygon points="0,-7 7,0 0,7 -7,0" fill="#ffffff" stroke="#0f3d3e" strokeWidth={2} />
          </g>
        )}

        {scene.visitXy && scene.radiusPx > 0 && (
          <circle
            cx={scene.visitXy.x}
            cy={scene.visitXy.y}
            r={scene.radiusPx}
            fill={flagged ? 'rgba(178, 65, 47, 0.16)' : 'rgba(47, 122, 79, 0.16)'}
            stroke={flagged ? '#b2412f' : '#2f7a4f'}
            strokeWidth={1.5}
          />
        )}

        {scene.visitXy && (
          <circle
            cx={scene.visitXy.x}
            cy={scene.visitXy.y}
            r={6.5}
            fill={flagged ? '#b2412f' : '#2f7a4f'}
            stroke="#ffffff"
            strokeWidth={2}
          />
        )}
      </svg>

      <div className="map-legend">
        <span>
          <span className="dot" style={{ color: flagged ? 'var(--bad)' : 'var(--ok)' }} /> Check-in pin
        </span>
        {scene.centroidXy && (
          <span>
            <b>◇</b> Pin {pincode} centre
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

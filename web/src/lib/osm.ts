export type OsmPoint = { lat: number; lng: number }

export const OSM_TILE_SIZE = 256

export function projectWorldPx(lat: number, lng: number, zoom: number): { x: number; y: number } {
  const clampedLat = Math.max(-85.05112878, Math.min(85.05112878, lat))
  const scale = OSM_TILE_SIZE * 2 ** zoom
  const x = ((lng + 180) / 360) * scale
  const sinLat = Math.sin((clampedLat * Math.PI) / 180)
  const y = (0.5 - Math.log((1 + sinLat) / (1 - sinLat)) / (4 * Math.PI)) * scale
  return { x, y }
}

export function buildOsmTiles(
  center: OsmPoint,
  zoom: number,
  viewWidth: number,
  viewHeight: number,
): {
  tiles: { key: string; url: string; left: number; top: number }[]
  originX: number
  originY: number
} {
  const maxTile = 2 ** zoom
  const centerPx = projectWorldPx(center.lat, center.lng, zoom)
  const originX = centerPx.x - viewWidth / 2
  const originY = centerPx.y - viewHeight / 2

  const startTx = Math.floor(originX / OSM_TILE_SIZE)
  const endTx = Math.floor((originX + viewWidth) / OSM_TILE_SIZE)
  const startTy = Math.floor(originY / OSM_TILE_SIZE)
  const endTy = Math.floor((originY + viewHeight) / OSM_TILE_SIZE)
  const tiles: { key: string; url: string; left: number; top: number }[] = []
  for (let tx = startTx; tx <= endTx; tx += 1) {
    for (let ty = startTy; ty <= endTy; ty += 1) {
      if (ty < 0 || ty >= maxTile) continue
      const wrappedX = ((tx % maxTile) + maxTile) % maxTile
      tiles.push({
        key: `${zoom}-${tx}-${ty}`,
        url: `https://tile.openstreetmap.org/${zoom}/${wrappedX}/${ty}.png`,
        left: tx * OSM_TILE_SIZE - originX,
        top: ty * OSM_TILE_SIZE - originY,
      })
    }
  }
  return { tiles, originX, originY }
}

/** The centre and zoom that show every point (W02, W12). */
export function fitViewport(points: OsmPoint[], viewWidth: number, viewHeight: number): { center: OsmPoint; zoom: number } {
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
    if (Math.abs(p2.x - p1.x) <= viewWidth * 0.72 && Math.abs(p2.y - p1.y) <= viewHeight * 0.68) {
      return { center, zoom: z }
    }
  }
  return { center, zoom: 4 }
}

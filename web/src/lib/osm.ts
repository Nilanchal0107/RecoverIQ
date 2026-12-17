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

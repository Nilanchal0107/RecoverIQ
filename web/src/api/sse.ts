import { send } from './client'

/** Shared Server-Sent Events consumer with `Last-Event-ID` resume and exponential backoff (O10, O49). */
export function subscribeSse<T>(
  path: string,
  onEvent: (event: T) => void,
  onStatus?: (connected: boolean) => void,
): () => void {
  const controller = new AbortController()
  let lastEventId: string | null = null
  let stopped = false

  async function run() {
    let backoffMs = 500
    while (!stopped) {
      try {
        const headers: Record<string, string> = { Accept: 'text/event-stream' }
        if (lastEventId) headers['Last-Event-ID'] = lastEventId
        const res = await send(path, {
          method: 'GET',
          headers,
          signal: controller.signal,
        })
        if (!res.ok || !res.body) {
          onStatus?.(false)
          if (res.status === 401 || res.status === 403 || res.status === 404) return
          throw new Error(`SSE HTTP ${res.status}`)
        }
        onStatus?.(true)
        backoffMs = 500
        const reader = res.body.getReader()
        const decoder = new TextDecoder()
        let buffer = ''
        while (!stopped) {
          const { value, done } = await reader.read()
          if (done) break
          buffer += decoder.decode(value, { stream: true })
          const blocks = buffer.split('\n\n')
          buffer = blocks.pop() ?? ''
          for (const block of blocks) {
            if (!block.trim() || block.startsWith(':')) continue
            let id: string | null = null
            const dataLines: string[] = []
            for (const line of block.split('\n')) {
              if (line.startsWith('id: ')) id = line.slice(4).trim()
              else if (line.startsWith('data: ')) dataLines.push(line.slice(6))
            }
            if (id) lastEventId = id
            if (dataLines.length) {
              try {
                onEvent(JSON.parse(dataLines.join('\n')) as T)
              } catch {
                // ignore malformed frames
              }
            }
          }
        }
      } catch {
        onStatus?.(false)
        if (stopped) return
        await new Promise((resolve) => setTimeout(resolve, backoffMs))
        backoffMs = Math.min(8000, backoffMs * 2)
      }
    }
  }

  void run()
  return () => {
    stopped = true
    controller.abort()
  }
}

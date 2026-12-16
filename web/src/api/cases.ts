import { buildQuery, call, send } from './client'
import type {
  CaseDetail,
  CaseSseEvent,
  CaseSummary,
  OverrideReasonCode,
  ScoreLanguage,
  TranscriptVersion,
  UnmaskField,
} from './types'

export type CaseQueueFilters = {
  status?: string
  track?: string
  band?: string
  asset_tag?: string
  default_flag?: string
  branch_id?: string
  region_id?: string
  portfolio_id?: string
  q?: string
  unmapped?: string
  limit?: string
  cursor?: string
}

export const listCases = (filters: CaseQueueFilters = {}, language: ScoreLanguage = 'en') =>
  call<{ items: CaseSummary[]; next_cursor: string | null }>(
    `/cases${buildQuery(filters)}`,
    { headers: { 'Accept-Language': language } },
    'Could not load the case queue.',
  )

export const getCaseDetail = (caseId: string, language: ScoreLanguage = 'en') =>
  call<CaseDetail>(
    `/cases/${caseId}`,
    { headers: { 'Accept-Language': language } },
    'Could not load case details.',
  )

export const unmaskCaseField = (caseId: string, field: UnmaskField, reason: string) =>
  call<{ field: UnmaskField; value: string | null }>(
    `/cases/${caseId}/unmask`,
    { method: 'POST', body: JSON.stringify({ field, reason }) },
    'Could not unmask field.',
  )

export const closeCase = (
  caseId: string,
  body: { version: number; close_reason: 'SETTLED' | 'WRITTEN_OFF'; reason: string },
) =>
  call<Partial<CaseSummary>>(
    `/cases/${caseId}/close`,
    { method: 'POST', body: JSON.stringify(body) },
    'Could not close case.',
  )

export const overrideCaseTrack = (
  caseId: string,
  body: {
    version: number
    track: 'DIGITAL' | 'FIELD'
    reason_code: OverrideReasonCode
    reason_text?: string
  },
  language: ScoreLanguage = 'en',
) =>
  call<CaseDetail>(
    `/cases/${caseId}/track-override`,
    {
      method: 'POST',
      headers: { 'Accept-Language': language },
      body: JSON.stringify(body),
    },
    'Could not override track.',
  )

export const clearCaseTrackOverride = (
  caseId: string,
  version: number,
  language: ScoreLanguage = 'en',
) =>
  call<CaseDetail>(
    `/cases/${caseId}/track-override/clear`,
    {
      method: 'POST',
      headers: { 'Accept-Language': language },
      body: JSON.stringify({ version }),
    },
    'Could not clear track override.',
  )

export function subscribeCaseEvents(
  caseId: string,
  onEvent: (event: CaseSseEvent) => void,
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
        const res = await send(`/cases/${caseId}/events`, {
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
                onEvent(JSON.parse(dataLines.join('\n')) as CaseSseEvent)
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
        backoffMs = Math.min(backoffMs * 2, 5000)
      }
    }
  }

  void run()
  return () => {
    stopped = true
    controller.abort()
  }
}

export async function fetchRecordingAudioUrl(recordingId: string): Promise<string> {
  const res = await send(`/recordings/${recordingId}/audio`, {})
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.message ?? 'Could not load call recording.')
  }
  const blob = await res.blob()
  return URL.createObjectURL(blob)
}

/** O57: a voice note's audio; each playback is audited (R16-BR1). */
export async function fetchNoteAudioUrl(noteId: string): Promise<string> {
  const res = await send(`/notes/${noteId}/audio`, {})
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.message ?? 'Could not load the voice note.')
  }
  return URL.createObjectURL(await res.blob())
}

/** O58: every transcript version, L2 and above (R20-BR7). */
export const listTranscriptVersions = (noteId: string) =>
  call<TranscriptVersion[]>(`/notes/${noteId}/transcript-versions`, {}, 'Could not load the transcript history.')

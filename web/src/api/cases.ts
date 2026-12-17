import { buildQuery, call, download, send } from './client'
import { subscribeSse } from './sse'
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

/** O8: the evidence pack of one case, always masked (R15-BR8, R15-BR9). */
export const downloadEvidencePack = (caseId: string, format: 'pdf' | 'json') =>
  download(`/cases/${caseId}/evidence-pack?format=${format}`, `evidence-${caseId}.${format}`, 'Could not export the evidence pack.')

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
  return subscribeSse<CaseSseEvent>(`/cases/${caseId}/events`, onEvent, onStatus)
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

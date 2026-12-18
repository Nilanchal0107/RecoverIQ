import { buildQuery, call } from './client'

/** O22 area: shares and mean are null when `too_few` (n < 10, R19-BR3). */
export type SentimentArea = {
  key: string
  n: number
  too_few: boolean
  band: 'NEGATIVE' | 'NEUTRAL' | 'POSITIVE' | null
  share_negative: number | null
  share_neutral: number | null
  share_positive: number | null
  mean: number | null
  top_reasons: string[]
  lat: number | null
  lng: number | null
}

export type SentimentWatchItem = {
  key: string
  level: 'STATE' | 'CITY'
  share_negative: number
  previous_share_negative: number
  rise: number
}

export type SentimentView = {
  as_of: string
  level: 'STATE' | 'CITY'
  scored_by_rules: boolean
  is_synthetic: boolean
  areas: SentimentArea[]
  watch_list: SentimentWatchItem[]
}

export const getSentiment = (level: 'STATE' | 'CITY', orgUnitId?: string) =>
  call<SentimentView>(`/sentiment${buildQuery({ level, org_unit_id: orgUnitId })}`, {}, 'Could not load sentiment.')

/** O78: "Run now" in demo mode (R19-BR6). */
export const runSentiment = () =>
  call<{ ran: boolean; reason?: string; new_signals?: number }>(
    '/sentiment/run',
    { method: 'POST' },
    'Could not run the sentiment batch.',
  )

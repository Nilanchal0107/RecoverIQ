import { useState } from 'react'
import { fetchNoteAudioUrl, listTranscriptVersions, type CaseTimelineItem, type TranscriptVersion } from '../../api'
import { formatErrorMessage, formatIstDateTime } from '../../lib/format'

const LANGUAGE: Record<string, string> = { en: 'English', hi: 'Hindi', mr: 'Marathi' }

/** A NOTE item on W04: text or transcript, language and the three times (R20-BR7, R20-BR8). */
export function NoteDetail({
  item,
  canPlay,
  canSeeHistory,
}: {
  item: CaseTimelineItem
  canPlay: boolean
  canSeeHistory: boolean
}) {
  const [audioUrl, setAudioUrl] = useState<string>()
  const [versions, setVersions] = useState<TranscriptVersion[]>()
  const [error, setError] = useState('')

  async function load<T>(fetch: () => Promise<T>, done: (value: T) => void) {
    setError('')
    try {
      done(await fetch())
    } catch (err) {
      setError(formatErrorMessage(err, 'Could not load this note.'))
    }
  }

  return (
    <div className="tl-note" style={{ marginTop: 6 }}>
      {item.text && (
        <p lang={item.language} style={{ margin: '4px 0', whiteSpace: 'pre-wrap' }}>
          {item.text}
        </p>
      )}
      <div className="muted" style={{ fontSize: 12 }}>
        {LANGUAGE[item.language ?? ''] ?? item.language}
        {item.captured_at && <> · captured {formatIstDateTime(item.captured_at, 'medium')} (phone)</>}
        {item.gps_time && <> · GPS {formatIstDateTime(item.gps_time, 'medium')}</>}
        {item.uploaded_at && <> · received {formatIstDateTime(item.uploaded_at, 'medium')}</>}
      </div>
      {(item.transcript_edited || item.premade) && (
        <div className="mono" style={{ fontSize: 12 }}>
          {item.transcript_edited && <>Edited · version {item.transcript_version}</>}
          {item.transcript_edited && item.premade && ' · '}
          {item.premade && 'Pre-made demo transcript'}
        </div>
      )}
      <div style={{ display: 'flex', gap: 8, marginTop: 6, flexWrap: 'wrap' }}>
        {item.has_audio && canPlay &&
          (audioUrl ? (
            <audio controls src={audioUrl} style={{ height: 32 }} />
          ) : (
            <button type="button" className="btn sm" onClick={() => load(() => fetchNoteAudioUrl(item.id), setAudioUrl)}>
              Play voice note (logged)
            </button>
          ))}
        {item.transcript_version && canSeeHistory && !versions && (
          <button
            type="button"
            className="btn sm"
            onClick={() => load(() => listTranscriptVersions(item.id), setVersions)}
          >
            {item.transcript_edited ? 'Original and history' : 'Transcript history'}
          </button>
        )}
      </div>
      {versions && (
        <ol style={{ margin: '6px 0 0', paddingLeft: 18 }}>
          {versions.map((v) => (
            <li key={v.version}>
              <span className="mono" style={{ fontSize: 12 }}>
                v{v.version} · {v.source === 'AI' ? `machine (${v.model_name} ${v.model_version})` : v.edited_by} ·{' '}
                {formatIstDateTime(v.created_at, 'medium')}
              </span>
              {v.text && (
                <div lang={item.language} style={{ whiteSpace: 'pre-wrap' }}>
                  {v.text}
                </div>
              )}
            </li>
          ))}
        </ol>
      )}
      {error && (
        <div className="callout bad" role="alert" style={{ marginTop: 6 }}>
          {error}
        </div>
      )}
    </div>
  )
}

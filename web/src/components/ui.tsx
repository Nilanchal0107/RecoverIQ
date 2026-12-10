import {
  Archive,
  CalendarCheck,
  CheckCircle2,
  ChevronUp,
  ChevronsUp,
  Circle,
  Flag,
  ListChecks,
  Loader,
  MapPin,
  MessageSquareWarning,
  Minus,
  Send,
  Sparkles,
} from 'lucide-react'
import type { AssetTag, CaseStatus, CaseTrack, ScoreBand } from '../api'
import type { Bucket, CaseStatus as MockCaseStatus } from '../data/mock'

const BUCKET_LABEL: Record<string, string> = {
  STANDARD: 'Standard',
  SMA_0: 'SMA-0',
  SMA_1: 'SMA-1',
  SMA_2: 'SMA-2',
  NPA: 'NPA',
  'SMA-0': 'SMA-0',
  'SMA-1': 'SMA-1',
  'SMA-2': 'SMA-2',
}

export function BucketBadge({ b }: { b: Bucket | AssetTag }) {
  const label = BUCKET_LABEL[b] ?? b
  const isNpa = b === 'NPA'
  const cls =
    b === 'STANDARD' || b === 'SMA_0' || b === 'SMA-0'
      ? 'b-neutral'
      : b === 'SMA_1' || b === 'SMA-1'
        ? 'b-warn'
        : 'b-bad'
  return (
    <span className={`badge ${cls}`} style={isNpa ? { fontWeight: 700 } : undefined}>
      {label}
    </span>
  )
}

const STATUS_META: Record<CaseStatus, { cls: string; label: string }> = {
  OPEN: { cls: 'b-neutral', label: 'Open' },
  IN_PROGRESS: { cls: 'b-info', label: 'In progress' },
  PTP: { cls: 'b-info', label: 'Promised' },
  DISPUTED: { cls: 'b-warn', label: 'Disputed' },
  PAID: { cls: 'b-ok', label: 'Paid' },
  CLOSED: { cls: 'b-neutral', label: 'Closed' },
}

function StatusIcon({ status }: { status: CaseStatus }) {
  if (status === 'IN_PROGRESS') return <Loader size={12} />
  if (status === 'PTP') return <CalendarCheck size={12} />
  if (status === 'DISPUTED') return <MessageSquareWarning size={12} />
  if (status === 'PAID') return <CheckCircle2 size={12} />
  if (status === 'CLOSED') return <Archive size={12} />
  return <Circle size={12} />
}

export function StatusBadge({
  s,
  flash = false,
}: {
  s: CaseStatus | MockCaseStatus
  flash?: boolean
}) {
  if (s in STATUS_META) {
    const meta = STATUS_META[s as CaseStatus]
    return (
      <span className={`badge ${meta.cls}${flash ? ' status-flash' : ''}`}>
        <StatusIcon status={s as CaseStatus} />
        {meta.label}
      </span>
    )
  }
  const map: Record<MockCaseStatus, string> = {
    Open: 'b-neutral',
    PTP: 'b-info',
    'Broken PTP': 'b-bad',
    Paid: 'b-ok',
    Dispute: 'b-warn',
  }
  return (
    <span className={`badge ${map[s as MockCaseStatus] ?? 'b-neutral'}`}>
      <span className="dot" />
      {s}
    </span>
  )
}

const BAND_META: Record<ScoreBand, { cls: string; label: string }> = {
  HIGH: { cls: 'b-bad', label: 'High' },
  MEDIUM: { cls: 'b-warn', label: 'Medium' },
  LOW: { cls: 'b-ok', label: 'Low' },
}

export function ScoreBadge({
  value,
  band,
  source,
  modelVersion,
}: {
  value: number
  band: ScoreBand
  source: 'RULES' | 'AI'
  modelVersion?: number
}) {
  const meta = BAND_META[band]
  return (
    <span className="score-wrap">
      <span className={`badge ${meta.cls} num`}>
        {band === 'HIGH' ? (
          <ChevronsUp size={13} />
        ) : band === 'MEDIUM' ? (
          <ChevronUp size={13} />
        ) : (
          <Minus size={13} />
        )}
        {meta.label} · {value}
      </span>
      <span className={`badge ${source === 'AI' ? 'b-info' : 'b-neutral'}`}>
        {source === 'AI' ? <Sparkles size={11} /> : <ListChecks size={11} />}
        {source === 'AI'
          ? `AI${modelVersion ? ` · v${modelVersion}` : ''}`
          : `Rules${modelVersion ? ` v${modelVersion}` : ''}`}
      </span>
    </span>
  )
}

export function TrackBadge({ track }: { track: CaseTrack }) {
  if (track === 'FIELD') {
    return (
      <span className="badge b-brand">
        <MapPin size={12} />
        Field
      </span>
    )
  }
  if (track === 'DIGITAL') {
    return (
      <span className="badge b-info">
        <Send size={12} />
        Digital
      </span>
    )
  }
  return (
    <span className="badge b-neutral">
      <Minus size={12} />
      Unrouted
    </span>
  )
}

export function DefaultFlagBadge() {
  return (
    <span className="badge b-bad">
      <Flag size={11} />
      Default
    </span>
  )
}

export function Score({ v }: { v: number }) {
  const color = v >= 70 ? 'var(--bad)' : v >= 55 ? 'var(--accent)' : v >= 35 ? 'var(--warn)' : 'var(--ok)'
  return (
    <span className="score num">
      <b style={{ width: 22, textAlign: 'right' }}>{v}</b>
      <span className="score-bar">
        <i style={{ width: `${v}%`, background: color }} />
      </span>
    </span>
  )
}

export function Kpi({ label, value, delta, up }: { label: string; value: string; delta: string; up?: boolean }) {
  return (
    <div className="card kpi">
      <div className="label">{label}</div>
      <div className="value num">{value}</div>
      <div className={`delta num ${up ? 'up' : 'down'}`}>{delta}</div>
    </div>
  )
}

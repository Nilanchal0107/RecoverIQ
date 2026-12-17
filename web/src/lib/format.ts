import { ApiError } from '../api/client'

export function formatErrorMessage(err: unknown, fallback = 'Something went wrong.'): string {
  if (err instanceof ApiError) {
    return err.errors.length ? err.errors.map((item) => item.message).join(' ') : err.message
  }
  return err instanceof Error ? err.message : fallback
}

export function formatIstDateTime(
  value: string | null | undefined,
  timeStyle: 'short' | 'medium' = 'short',
): string {
  if (!value) return ''
  return new Intl.DateTimeFormat('en-IN', {
    dateStyle: 'medium',
    timeStyle,
    timeZone: 'Asia/Kolkata',
  }).format(new Date(value))
}

export function toIstLocalInput(value: string | null | undefined): string {
  if (!value) return ''
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Kolkata',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  }).formatToParts(new Date(value))
  const get = (key: string) => parts.find((part) => part.type === key)?.value ?? ''
  return `${get('year')}-${get('month')}-${get('day')}T${get('hour')}:${get('minute')}`
}

export function istLocalInputToIso(localInput: string): string {
  return new Date(`${localInput}:00+05:30`).toISOString()
}

export function istDayBoundary(dateInput: string, endOfDay: boolean): string {
  return dateInput ? `${dateInput}T${endOfDay ? '23:59:59' : '00:00:00'}+05:30` : ''
}

export function formatInrFromPaise(paise: number | null | undefined): string {
  if (paise === null || paise === undefined) return '—'
  const rupees = paise / 100
  const hasDecimals = paise % 100 !== 0
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: hasDecimals ? 2 : 0,
    maximumFractionDigits: hasDecimals ? 2 : 0,
  }).format(rupees)
}

export function formatAsOfClock(iso: string): string {
  return new Intl.DateTimeFormat('en-IN', {
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
    timeZone: 'Asia/Kolkata',
  }).format(new Date(iso))
}

export function formatShortDate(iso: string): string {
  if (!iso) return ''
  return new Intl.DateTimeFormat('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'Asia/Kolkata',
  }).format(new Date(iso))
}

export function formatPct(rate: number): string {
  return `${(rate * 100).toFixed(1)}%`
}

/** The India date of `now` plus `days`, as yyyy-mm-dd for a date input. */
export function istDate(now: number, days = 0): string {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata' }).format(new Date(now + days * 86_400_000))
}

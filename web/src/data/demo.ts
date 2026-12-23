// Static sample data for the judges' demo. Every name, number and place here is synthetic, and it shows only
// when the lender is in demo mode. Nothing here is read from or written to the API.
// shortcut: the samples ignore the branch, portfolio and date filters; seed the database if they must follow them.
import type { DashboardLivePin, DashboardSummary, SentimentArea, SentimentView } from '../api'
import { istDate } from '../lib/format'

const LEAD_AGENT = 'Rohan Patil'
const minutesBefore = (now: string, minutes: number) => new Date(Date.parse(now) - minutes * 60_000).toISOString()

export const isDemoId = (id: string) => id.startsWith('demo-')

// agent, branch, lat, lng, pin code, borrower, loan last 4, minutes ago (the newest first)
const VISITS: [string, string, number, number, string, string, string, number][] = [
  [LEAD_AGENT, 'Thane-Kalyan', 19.187, 72.97, '400602', 'S. D.', '4821', 6],
  [LEAD_AGENT, 'Thane-Kalyan', 19.199, 72.997, '400605', 'A. J.', '1937', 29],
  [LEAD_AGENT, 'Thane-Kalyan', 19.174, 73.024, '400612', 'F. A.', '7750', 54],
  ['Suresh Wagh', 'Navi Mumbai-Panvel', 19.077, 72.999, '400703', 'R. Y.', '3084', 61],
  ['Sneha Rane', 'Mumbai Eastern Suburbs', 19.1726, 72.9425, '400080', 'P. K.', '6612', 68],
  ['Dinesh Yadav', 'Mumbai Western Suburbs', 19.136, 72.829, '400053', 'I. S.', '2295', 77],
  ['Sneha Rane', 'Mumbai Eastern Suburbs', 19.118, 72.911, '400076', 'M. I.', '5140', 96],
  ['Suresh Wagh', 'Navi Mumbai-Panvel', 19.135, 73.002, '400701', 'V. C.', '8863', 104],
  ['Dinesh Yadav', 'Mumbai Western Suburbs', 19.0596, 72.84, '400050', 'N. K.', '4478', 121],
]

export const demoCalls = (now: string) => [
  { at: minutesBefore(now, 14), agent: LEAD_AGENT, borrower: 'L. P.', last4: '9026', seconds: 134, outcome: 'Promised to pay ₹4,500' },
  { at: minutesBefore(now, 38), agent: LEAD_AGENT, borrower: 'D. G.', last4: '3371', seconds: 86, outcome: 'Asked for a call back' },
  { at: minutesBefore(now, 63), agent: LEAD_AGENT, borrower: 'S. S.', last4: '6608', seconds: 171, outcome: 'Promised to pay ₹2,800' },
]

export const demoPayments = (now: string) => [
  { at: minutesBefore(now, 5), agent: LEAD_AGENT, borrower: 'S. D.', last4: '4821', source: 'UPI', paise: 450_000 },
  { at: minutesBefore(now, 27), agent: LEAD_AGENT, borrower: 'A. J.', last4: '1937', source: 'UPI', paise: 620_000 },
  { at: minutesBefore(now, 52), agent: LEAD_AGENT, borrower: 'F. A.', last4: '7750', source: 'Cash', paise: 315_000 },
]

const sum = (values: number[]) => values.reduce((a, b) => a + b, 0)

/** Adds the sample visits, calls and payments to today's real ones (W02). */
export function withDemoToday(data: DashboardSummary): DashboardSummary {
  if (!data.demo_mode) return data
  const { today } = data
  const pins: DashboardLivePin[] = VISITS.map(([agent, branch, lat, lng, pincode, borrower, last4, ago], i) => ({
    visit_id: `demo-${i}`,
    case_id: '',
    branch_id: null,
    branch_name: branch,
    agent_id: `demo-${agent}`,
    agent_name: agent,
    lat,
    lng,
    at: minutesBefore(data.as_of, ago),
    loan_account_last4: last4,
    borrower_masked: borrower,
    pincode,
    flags: [],
    review_state: 'NONE',
    verified: true,
  }))
  const payments = demoPayments(data.as_of)

  const checkins = [...today.last_checkins]
  for (const pin of pins) {
    const at = checkins.findIndex((c) => c.agent_name.startsWith(pin.agent_name))
    if (at >= 0) checkins[at] = { ...checkins[at], visits_today: checkins[at].visits_today + 1 }
    else checkins.push({ ...pin, last_checkin_at: pin.at, visits_today: 1 })
  }

  return {
    ...data,
    today: {
      ...today,
      pins: [...today.pins, ...pins],
      visits_count: today.visits_count + pins.length,
      calls_count: today.calls_count + demoCalls(data.as_of).length,
      payments_count: today.payments_count + payments.length,
      payments_amount_paise: today.payments_amount_paise + sum(payments.map((p) => p.paise)),
      last_checkins: checkins,
      branch_counts: today.branch_counts.map((b) => ({
        ...b,
        visits_today: b.visits_today + pins.filter((p) => p.branch_name === b.branch_name).length,
      })),
    },
  }
}

// area, borrowers, % negative, % neutral, % positive, lat, lng, top reasons
type AreaRow = [string, number, number, number, number, number, number, string[]]
const CITIES: AreaRow[] = [
  ['Mumbai', 86, 24, 31, 45, 19.076, 72.877, ['HARDSHIP', 'REFUSED', 'PROMISE_BROKEN']],
  ['Thane', 64, 18, 28, 54, 19.218, 72.978, ['HARDSHIP', 'PROMISE_BROKEN']],
  ['Navi Mumbai', 41, 17, 29, 54, 19.033, 73.03, ['PROMISE_BROKEN', 'HARDSHIP']],
  ['Kalyan', 37, 55, 27, 18, 19.243, 73.135, ['HARDSHIP', 'PROMISE_BROKEN', 'REFUSED']],
  ['Mira-Bhayandar', 22, 32, 41, 27, 19.295, 72.854, ['REFUSED', 'HARDSHIP']],
  ['Panvel', 19, 26, 42, 32, 18.99, 73.117, ['HARDSHIP']],
  ['Bhiwandi', 14, 57, 29, 14, 19.297, 73.063, ['HARDSHIP', 'REFUSED', 'PROMISE_BROKEN']],
]
const STATES: AreaRow[] = [
  ['Maharashtra', 312, 28, 32, 40, 19.45, 74.6, ['HARDSHIP', 'PROMISE_BROKEN', 'REFUSED']],
  ['Gujarat', 58, 17, 30, 53, 22.6, 71.8, ['PROMISE_BROKEN', 'HARDSHIP']],
  ['Karnataka', 44, 30, 39, 31, 15.0, 75.9, ['HARDSHIP', 'REFUSED']],
  ['Madhya Pradesh', 33, 56, 26, 18, 23.4, 77.8, ['HARDSHIP', 'PROMISE_BROKEN']],
]

export function demoSentiment(level: SentimentView['level'], now: string): SentimentView {
  const areas = (level === 'CITY' ? CITIES : STATES).map(([key, n, neg, neu, pos, lat, lng, top_reasons]): SentimentArea => {
    const mean = (pos - neg) / 100
    return {
      key,
      n,
      too_few: false,
      band: mean < -0.33 ? 'NEGATIVE' : mean > 0.33 ? 'POSITIVE' : 'NEUTRAL',
      share_negative: neg / 100,
      share_neutral: neu / 100,
      share_positive: pos / 100,
      mean,
      top_reasons,
      lat,
      lng,
    }
  })
  return {
    as_of: now,
    level,
    scored_by_rules: false,
    is_synthetic: true,
    areas,
    watch_list:
      level === 'CITY'
        ? [
            { key: 'Bhiwandi', level, share_negative: 0.57, previous_share_negative: 0.41, rise: 0.16 },
            { key: 'Kalyan', level, share_negative: 0.55, previous_share_negative: 0.43, rise: 0.12 },
          ]
        : [],
  }
}

export type AgentDay = {
  agent: string
  branch: string
  visits: number
  calls: number
  promises: number
  payments: number
  paise: number
  flags: number
}
export type DailyReport = Omit<AgentDay, 'agent' | 'branch'> & { date: string; agents: AgentDay[] }

const AGENTS = [...new Map(VISITS.map(([agent, branch]) => [agent, branch]))]

/** The last 7 days, the newest first. Today's row holds the same visits, calls and payments as the Overview. */
export function demoReports(now: string): DailyReport[] {
  return Array.from({ length: 7 }, (_, day) => {
    const agents = AGENTS.map(([agent, branch], i): AgentDay => {
      if (day === 0) {
        const calls = demoCalls(now).filter((c) => c.agent === agent)
        const payments = demoPayments(now).filter((p) => p.agent === agent)
        return {
          agent,
          branch,
          visits: VISITS.filter((v) => v[0] === agent).length,
          calls: calls.length,
          promises: calls.filter((c) => c.outcome.startsWith('Promised')).length,
          payments: payments.length,
          paise: sum(payments.map((p) => p.paise)),
          flags: 0,
        }
      }
      const payments = 1 + ((day * 2 + i) % 3)
      return {
        agent,
        branch,
        visits: 4 + ((day + i * 2) % 4),
        calls: 3 + ((day * 3 + i) % 5),
        promises: 1 + ((day + i) % 3),
        payments,
        paise: payments * (520_000 + ((day * 7 + i * 5) % 9) * 45_000),
        flags: day === 3 && i === 1 ? 1 : 0,
      }
    })
    const total = (key: Exclude<keyof AgentDay, 'agent' | 'branch'>) => sum(agents.map((a) => a[key]))
    return {
      date: istDate(Date.parse(now), -day),
      agents,
      visits: total('visits'),
      calls: total('calls'),
      promises: total('promises'),
      payments: total('payments'),
      paise: total('paise'),
      flags: total('flags'),
    }
  })
}

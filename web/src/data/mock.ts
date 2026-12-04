// Synthetic demo data. Every name, number and account here is generated.
// Seeded so screens look the same on every load.

let seed = 20270101
function rand() {
  seed = (seed * 1664525 + 1013904223) % 4294967296
  return seed / 4294967296
}
const pick = <T,>(a: readonly T[]) => a[Math.floor(rand() * a.length)]
const between = (lo: number, hi: number) => Math.floor(lo + rand() * (hi - lo + 1))

const FIRST = ['Rahul', 'Priya', 'Sandeep', 'Anjali', 'Vikram', 'Sneha', 'Amit', 'Pooja', 'Rohit', 'Kavita', 'Suresh', 'Neha', 'Manoj', 'Swati', 'Ganesh', 'Deepa', 'Ajay', 'Meena', 'Prakash', 'Rekha', 'Nitin', 'Sunita', 'Yogesh', 'Asha', 'Imran', 'Farah', 'Santosh', 'Lata']
const LAST = ['Patil', 'Deshmukh', 'Jadhav', 'Shinde', 'Pawar', 'Kulkarni', 'More', 'Gaikwad', 'Sharma', 'Yadav', 'Shaikh', 'Chavan', 'Joshi', 'Kadam', 'Bhosale', 'Naik', 'Ansari', 'Salunkhe']

export const BRANCHES = [
  { city: 'Thane', state: 'Maharashtra', pins: ['400601', '400604', '400607', '400610'] },
  { city: 'Kalyan', state: 'Maharashtra', pins: ['421301', '421304', '421306'] },
  { city: 'Navi Mumbai', state: 'Maharashtra', pins: ['400703', '400706', '400614'] },
  { city: 'Pune', state: 'Maharashtra', pins: ['411001', '411014', '411028', '411041'] },
  { city: 'Nashik', state: 'Maharashtra', pins: ['422001', '422005', '422010'] },
  { city: 'Surat', state: 'Gujarat', pins: ['395003', '395007', '395009'] },
  { city: 'Indore', state: 'Madhya Pradesh', pins: ['452001', '452010', '452016'] },
] as const

const PRODUCTS = ['Two-wheeler', 'Personal loan', 'Consumer durable', 'Microfinance (JLG)', 'Used car'] as const

export type Bucket = 'SMA-0' | 'SMA-1' | 'SMA-2' | 'NPA'
export type Channel = 'Field' | 'Digital'
export type CaseStatus = 'Open' | 'PTP' | 'Broken PTP' | 'Paid' | 'Dispute'

export interface Case {
  id: string
  loanNo: string
  borrower: string
  phoneMasked: string
  product: (typeof PRODUCTS)[number]
  city: string
  state: string
  pin: string
  emi: number
  overdue: number
  dpd: number
  bucket: Bucket
  bounces: number
  score: number
  reasons: string[]
  channel: Channel
  status: CaseStatus
  agent?: string
  lastAction: string
  lang: 'Marathi' | 'Hindi' | 'Gujarati' | 'English'
}

export const AGENTS = [
  { id: 'AG-104', name: 'Sachin Bhosale', city: 'Thane', iibf: true, capacity: 30 },
  { id: 'AG-117', name: 'Kiran Jadhav', city: 'Kalyan', iibf: true, capacity: 30 },
  { id: 'AG-121', name: 'Mohsin Shaikh', city: 'Navi Mumbai', iibf: true, capacity: 28 },
  { id: 'AG-132', name: 'Vaishali Pawar', city: 'Pune', iibf: true, capacity: 30 },
  { id: 'AG-138', name: 'Dnyaneshwar More', city: 'Pune', iibf: false, capacity: 25 },
  { id: 'AG-145', name: 'Rupesh Naik', city: 'Nashik', iibf: true, capacity: 26 },
  { id: 'AG-152', name: 'Hardik Solanki', city: 'Surat', iibf: true, capacity: 30 },
  { id: 'AG-160', name: 'Arvind Chouhan', city: 'Indore', iibf: true, capacity: 28 },
]

function bucketFor(dpd: number): Bucket {
  if (dpd <= 30) return 'SMA-0'
  if (dpd <= 60) return 'SMA-1'
  if (dpd <= 90) return 'SMA-2'
  return 'NPA'
}

function build(): Case[] {
  const out: Case[] = []
  for (let i = 0; i < 64; i++) {
    const b = pick(BRANCHES)
    const product = pick(PRODUCTS)
    const emi = product === 'Used car' ? between(9, 18) * 1000 : product === 'Microfinance (JLG)' ? between(12, 30) * 100 : between(18, 75) * 100
    const dpd = Math.min(178, Math.floor(Math.pow(rand(), 1.6) * 150) + 3)
    const missed = Math.max(1, Math.ceil(dpd / 30))
    const bounces = Math.min(missed + between(0, 1), 5)
    const brokenPtp = rand() < 0.28
    const unreachable = rand() < 0.2
    let score = Math.round(Math.min(96, 8 + dpd * 0.3 + bounces * 4 + (brokenPtp ? 11 : 0) + (unreachable ? 7 : 0) + rand() * 14 - (rand() < 0.3 ? 9 : 0)))
    score = Math.max(6, score)
    const reasons: string[] = []
    reasons.push(`${bucketFor(dpd)} · ${dpd} days past due`)
    if (bounces >= 2) reasons.push(`${bounces} bounced EMIs in the last 6 months`)
    if (brokenPtp) reasons.push(`Broken PTP on ${between(2, 28)} Nov`)
    if (unreachable) reasons.push('Unreachable on last 3 calls')
    if (reasons.length < 3) reasons.push(bounces <= 1 ? 'First missed EMI in 12 months' : rand() < 0.5 ? 'Partial payment last month' : 'Contact number changed in Oct')
    const channel: Channel = score >= 55 ? 'Field' : 'Digital'
    const status: CaseStatus = rand() < (score < 50 ? 0.14 : 0.03) ? 'Paid' : brokenPtp ? 'Broken PTP' : rand() < 0.22 ? 'PTP' : rand() < 0.05 ? 'Dispute' : 'Open'
    const agent = channel === 'Field' ? AGENTS.find((a) => a.city === b.city && a.iibf)?.name : undefined
    out.push({
      id: `C-${(24810 + i * 37).toString()}`,
      loanNo: `${product === 'Used car' ? 'UC' : product === 'Two-wheeler' ? 'TW' : product === 'Microfinance (JLG)' ? 'MF' : product === 'Personal loan' ? 'PL' : 'CD'}${between(1000000, 9999999)}`,
      borrower: `${pick(FIRST)} ${pick(LAST)}`,
      phoneMasked: `98${between(10, 99)}xxxx${between(10, 99)}`,
      product,
      city: b.city,
      state: b.state,
      pin: pick(b.pins),
      emi,
      overdue: emi * missed,
      dpd,
      bucket: bucketFor(dpd),
      bounces,
      score,
      reasons: reasons.slice(0, 3),
      channel,
      status,
      agent,
      lastAction: pick(['Visit logged', 'SMS reminder sent', 'Call — no answer', 'PTP captured', 'Email reminder sent', 'Payment link opened', 'Pre-visit notice sent']),
      lang: b.state === 'Gujarat' ? 'Gujarati' : b.state === 'Madhya Pradesh' ? 'Hindi' : rand() < 0.7 ? 'Marathi' : 'Hindi',
    })
  }
  return out.sort((a, b) => b.score - a.score)
}

export const CASES = build()

export const KPIS = {
  accounts: 2148,
  overdue: 4.86, // crore
  collectedMtd: 1.27, // crore
  efficiency: 71.4,
  ptpKept: 63.2,
  costPerRecovery: 3.1, // ₹ per ₹100 recovered
}

export const AGEING = [
  { bucket: 'SMA-0', label: '1–30', accounts: 1094, amount: 1.62 },
  { bucket: 'SMA-1', label: '31–60', accounts: 541, amount: 1.21 },
  { bucket: 'SMA-2', label: '61–90', accounts: 298, amount: 0.94 },
  { bucket: 'NPA', label: '90+', accounts: 215, amount: 1.09 },
]

export const TREND = [
  { week: '13 Oct', collected: 22.4, billed: 34.1 },
  { week: '20 Oct', collected: 24.9, billed: 33.8 },
  { week: '27 Oct', collected: 21.7, billed: 35.2 },
  { week: '3 Nov', collected: 26.3, billed: 34.6 },
  { week: '10 Nov', collected: 27.8, billed: 36.0 },
  { week: '17 Nov', collected: 25.1, billed: 35.4 },
  { week: '24 Nov', collected: 29.6, billed: 37.1 },
  { week: '1 Dec', collected: 31.2, billed: 38.0 },
]

export const STATE_SENTIMENT = [
  { state: 'Maharashtra', cases: 1612, positive: 41, neutral: 37, negative: 22 },
  { state: 'Gujarat', cases: 318, positive: 46, neutral: 35, negative: 19 },
  { state: 'Madhya Pradesh', cases: 218, positive: 33, neutral: 38, negative: 29 },
]

export const LEADERBOARD = [
  { name: 'Vaishali Pawar', city: 'Pune', recovered: 6.84, cases: 29, ptpKept: 74, difficulty: 1.12, flags: 0 },
  { name: 'Hardik Solanki', city: 'Surat', recovered: 6.21, cases: 30, ptpKept: 71, difficulty: 0.98, flags: 0 },
  { name: 'Sachin Bhosale', city: 'Thane', recovered: 5.97, cases: 30, ptpKept: 68, difficulty: 1.18, flags: 1 },
  { name: 'Mohsin Shaikh', city: 'Navi Mumbai', recovered: 5.12, cases: 27, ptpKept: 66, difficulty: 1.05, flags: 0 },
  { name: 'Kiran Jadhav', city: 'Kalyan', recovered: 4.88, cases: 28, ptpKept: 61, difficulty: 1.21, flags: 0 },
  { name: 'Rupesh Naik', city: 'Nashik', recovered: 4.02, cases: 24, ptpKept: 58, difficulty: 0.94, flags: 2 },
  { name: 'Arvind Chouhan', city: 'Indore', recovered: 3.76, cases: 26, ptpKept: 55, difficulty: 1.09, flags: 0 },
]

export const RULES = [
  { id: 'CR-01', name: 'Contact window', detail: 'Calls, visits and messages only between 08:00 and 19:00', ref: 'RBI para 100Y(4)', scope: 'All channels', blocked: 37 },
  { id: 'CR-02', name: 'Call recording', detail: 'Recovery calls recorded, borrower informed, kept 6 months', ref: 'RBI para 100P', scope: 'Calls', blocked: 0 },
  { id: 'CR-03', name: 'Pre-visit notice', detail: 'Agency details sent at least one day before first visit', ref: 'RBI para 100L', scope: 'Field visits', blocked: 12 },
  { id: 'CR-04', name: 'Certified agents only', detail: 'Allocation limited to IIBF-certified agents', ref: 'RBI para 100I', scope: 'Allocation', blocked: 4 },
  { id: 'CR-05', name: 'Receipt on collection', detail: 'Receipt issued as soon as payment is confirmed', ref: 'RBI para 100Y(9)', scope: 'Payments', blocked: 0 },
  { id: 'CR-06', name: 'Frequency cap', detail: 'Max 3 reminders per borrower per 7 days, all loans combined', ref: 'RBI para 100Z', scope: 'Digital', blocked: 58 },
  { id: 'CR-07', name: 'Grievance footer', detail: 'Grievance officer contact on every recovery message', ref: 'RBI para 100AA', scope: 'Digital', blocked: 0 },
]

export const BLOCKED_EVENTS = [
  { time: '19:04', who: 'Nudge engine', action: 'SMS reminder to C-24847', rule: 'CR-01', note: 'Outside 08:00–19:00' },
  { time: '18:51', who: 'Kiran Jadhav', action: 'Visit check-in, C-25106', rule: 'CR-03', note: 'Visitable from 06 Dec 10:12' },
  { time: '17:22', who: 'Nudge engine', action: 'WhatsApp reminder to C-24921', rule: 'CR-06', note: '3 of 3 sent this week' },
  { time: '15:40', who: 'Allocation run #418', action: 'Assign 6 cases to AG-138', rule: 'CR-04', note: 'Agent certificate missing' },
  { time: '11:09', who: 'Nudge engine', action: 'Email reminder to C-25291', rule: 'CR-06', note: '3 of 3 sent this week' },
]

export const inr = (n: number) => '₹' + n.toLocaleString('en-IN')

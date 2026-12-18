import { cashTakenToday, STATUTORY_CASH_LIMIT } from "./cash";
import { openDb } from "./db";
import { istDateIso, istHhMm, ScoreReasonItem } from "./format";
import {
  collectPhoneWarnings,
  countConsecutiveMissedMeetings,
  graceDaysRemainingWithin30d,
  PhoneWarningItem,
  recentCheckInWithinCooldown,
} from "./visit";

export type CaseStatus = "OPEN" | "IN_PROGRESS" | "PTP" | "DISPUTED" | "PAID" | "CLOSED";
export type RiskBand = "HIGH" | "MEDIUM" | "LOW";
export type AssetTag = "STANDARD" | "SMA_0" | "SMA_1" | "SMA_2" | "NPA";
export type WhoReached =
  | "BORROWER" | "GUARANTOR" | "OTHER_PERSON" | "NO_ANSWER" | "UNREACHABLE"
  | "WRONG_NUMBER" | "NOBODY_HOME" | "ADDRESS_NOT_FOUND" | "SHIFTED";
export type OutcomeResult =
  | "PROMISED" | "PAID_NOW" | "CLAIMS_PAID" | "DISPUTE" | "CALLBACK" | "REFUSED" | "HARDSHIP";
export type DisputeType = "PAID_CLAIM" | "AMOUNT_WRONG" | "NOT_MY_LOAN" | "AGENT_CONDUCT" | "OTHER";
export type SortMode = "queue" | "nearest";

type RawCase = {
  id: string; borrower_id: string; loan_account_id: string; portfolio_id: string;
  status: CaseStatus; dpd: number; asset_tag: AssetTag; track: string;
  overdue_amount: number; pending_amount: number; latest_score_id?: string | null;
  latest_score_value?: number | null; default_flag?: boolean;
  is_synthetic?: boolean; distance_km?: number | null; pin_lat?: number | null; pin_lng?: number | null;
  opened_at?: string | null; reassigned_at?: string | null;
};
type RawBorrower = {
  id: string; name: string | null; email: string | null; address: string | null;
  pincode: string; city: string | null; state: string; preferred_language: "en" | "hi" | "mr";
  sentiment_band?: "NEGATIVE" | "NEUTRAL" | "POSITIVE" | null;
  sentiment_signals?: { reason: string; value: -1 | 0 | 1; label_by: "AI" | "RULES"; occurred_at: string }[]; // R19-BR4: last 90 days, newest first
};
type RawLoan = {
  id: string; case_id: string; loan_account_no: string; emi_amount: number;
  overdue_principal: number; overdue_interest: number; penal_charges: number;
  penal_reason?: string | null; oldest_unpaid_due_date: string; missed_emis?: number | null;
};
type RawAllocation = {
  id: string; case_id: string; state: "ACTIVE" | "ENDED"; end_reason?: string | null;
  ended_at?: string | null; confirmed_at?: string | null; is_mine?: boolean;
  visitable_from: string | null; awaiting_post_date?: boolean;
};
type RawScore = {
  id: string; case_id: string; value: number; band: RiskBand; reasons: ScoreReasonItem[];
  source: "AI" | "RULES"; model_version?: number; computed_at: string;
};
type RawPromise = {
  id: string; case_id: string; amount: number; due_date: string; state: string;
  borrower_words?: string | null; judged_at?: string | null; created_at: string;
};
type RawDispute = {
  id: string; case_id: string; type: DisputeType; note?: string | null; state: string;
  updated_at?: string | null; created_at: string;
};
type RawPayment = {
  id: string; case_id: string; source: string; amount: number; state: string;
  collected_at?: string | null; confirmed_at?: string | null; created_at: string;
};
/** E15: the server owns it. `short_url` is the address in the QR code. */
export type PaymentLink = {
  id: string; case_id?: string; amount: number; short_url: string; status: "CREATED" | "PAID" | "EXPIRED" | "CANCELLED";
  expire_by: string; created_at?: string;
};
type RawAttempt = {
  id: string; case_id: string; kind: string; channel: string; template_key?: string | null;
  status: string; guard_result: string; rule_ids?: string[] | null;
  call_duration_s?: number | null; recording_id?: string | null; retain_until?: string | null;
  sent_at?: string | null; created_at: string;
};
type RawOutcome = {
  id: string; case_id: string; contact_attempt_id?: string | null; visit_id?: string | null;
  who_reached: WhoReached; result?: OutcomeResult | null; callback_at?: string | null;
  note?: string | null; received_at?: string | null; created_at?: string | null;
};
type RawTask = {
  id: string; case_id: string; kind: string; due_at: string; state: string; created_at: string;
};
export type RawVisit = {
  id: string; case_id: string; is_mine?: boolean;
  lat?: number | null; lng?: number | null; accuracy_m?: number | null;
  accuracy_band: string; fix_source: string; mocked?: boolean;
  gps_time?: string | null; device_time?: string | null; uptime_ms?: number | null;
  received_at?: string | null; distance_m?: number | null; flags?: string[] | null;
  sync_result?: string | null; rule_ids?: string[] | null;
  created_at?: string | null;
};
/** E13 as pulled, or the phone's own copy before sync (R20). `audio_uri` stays on the phone until upload. */
export type RawNote = {
  id: string; case_id: string; is_mine?: boolean; kind?: "TEXT" | "VOICE"; language: string; text?: string | null;
  state?: string; transcribe_attempts?: number; duration_s?: number | null;
  captured_at: string; uploaded_at?: string | null; audio_uri?: string | null; audio_uploaded?: boolean;
  transcript?: string | null; transcript_version?: number | null; created_at?: string | null;
};
export type RawMfiMeeting = {
  id: string; case_id: string; borrower_id: string; meeting_date: string; attended: boolean;
  device_time?: string | null; gps_time?: string | null; created_at?: string | null;
};
type RawPortfolio = { id: string; code: string; name: string; product: string };
type RawRule = { id: string; portfolio_id: string; kind: string; params: Record<string, unknown> };

export type WorklistItem = {
  id: string;
  borrowerId: string;
  borrowerName: string;
  pincode: string;
  city: string | null;
  state: string;
  address: string | null;
  preferredLanguage: "en" | "hi" | "mr";
  loanAccountNo: string;
  assetTag: AssetTag;
  dpd: number;
  overdueAmount: number;
  pendingAmount: number;
  status: CaseStatus;
  defaultFlag: boolean;
  isSynthetic: boolean;
  scoreValue: number | null;
  scoreBand: RiskBand | null;
  scoreSource: "AI" | "RULES" | null;
  modelVersion: number | null;
  scoreReasons: ScoreReasonItem[];
  distanceKm: number | null;
  pinLat: number | null;
  pinLng: number | null;
  visitableFrom: string | null;
  awaitingPostDate: boolean;
  notVisitable: boolean;
  openPromiseDue: string | null;
  openPromiseAmount: number | null;
  dueToday: boolean;
  brokenSinceSync: boolean;
  followUpRest: boolean;
  unsentCount: number;
  readOnly: boolean;
  reassignedAt: string | null;
  tier: "TOP" | "MIDDLE" | "BOTTOM";
};

export type TimelineEntry = {
  id: string;
  atMs: number;
  timestampIso: string;
  pendingSync: boolean;
} & (
  | { kind: "outcome"; raw: RawOutcome }
  | { kind: "attempt"; raw: RawAttempt }
  | { kind: "promise"; raw: RawPromise }
  | { kind: "dispute"; raw: RawDispute }
  | { kind: "payment"; raw: RawPayment }
  | { kind: "allocation"; raw: RawAllocation }
  | { kind: "task"; raw: RawTask }
  | { kind: "visit"; raw: RawVisit }
  | { kind: "mfi_meeting"; raw: RawMfiMeeting }
  | { kind: "note"; raw: RawNote }
);

export type CaseDetailData = {
  item: WorklistItem;
  loan: {
    last4: string;
    emiAmount: number;
    overduePrincipal: number;
    overdueInterest: number;
    penalCharges: number;
    penalReason: string | null;
    oldestUnpaidDueDate: string;
    missedEmis: number | null;
  };
  borrower: {
    name: string;
    email: string | null;
    address: string | null;
    pincode: string;
    city: string | null;
    state: string;
    preferredLanguage: "en" | "hi" | "mr";
    sentimentBand: "NEGATIVE" | "NEUTRAL" | "POSITIVE" | null;
    sentimentSignals: { reason: string; value: -1 | 0 | 1; label_by: "AI" | "RULES"; occurred_at: string }[];
  };
  portfolio: RawPortfolio | null;
  contactWindow: { start: string; end: string };
  farVisitKm: number;
  cashLimit: number; // paise (CR-19)
  cashToday: number; // paise: the cash of this borrower today that the phone knows
  recentVisitAt: string | null;
  mfiMeetings: RawMfiMeeting[];
  warnings: PhoneWarningItem[];
  graceDaysLeft: number | null;
  compliance: {
    outsideWindow: boolean;
    notVisitable: boolean;
    awaitingPostDate: boolean;
    conductDisputeOpen: boolean;
    anyDisputeOpen: boolean;
    tamilNaduWarning: boolean;
    isMfiPortfolio: boolean;
    missedMfiStreak: number;
    mfiGateBlocked: boolean;
    isTerminal: boolean;
    canContact: boolean;
    canCheckIn: boolean;
    canAct: boolean;
  };
  paymentLinks: PaymentLink[];
  timeline: TimelineEntry[];
  effectiveNowMs: number;
  demoMode: boolean;
};

export type AgentProfileData = {
  id: string;
  agent_name: string;
  agency_name: string;
  agency_address: string;
  lender_name: string;
  lender_type?: string;
  gro_name: string;
  gro_phone: string;
  gro_email: string;
  gro_address: string;
  id_card_no: string;
  auth_letter_ref: string;
  authorised_from: string;
  authorised_until: string;
  photo_ref: string;
  home_pincode: string;
  iibf_cert_no: string | null;
  iibf_valid_until: string | null;
  engaged_before_effective_date?: boolean;
};

function compareQueueOrder(a: WorklistItem, b: WorklistItem): number {
  if (a.scoreValue !== b.scoreValue) {
    if (a.scoreValue === null) return 1;
    if (b.scoreValue === null) return -1;
    return b.scoreValue - a.scoreValue;
  }
  if (a.dpd !== b.dpd) return b.dpd - a.dpd;
  if (a.overdueAmount !== b.overdueAmount) return b.overdueAmount - a.overdueAmount;
  return a.id === b.id ? 0 : b.id > a.id ? 1 : -1;
}

/** R05-BR3 ordering: promises due today or broken since last sync float to top, not-visitable sink to bottom. */
export function sortWorklist(items: WorklistItem[], mode: SortMode): WorklistItem[] {
  const rankTier = (item: WorklistItem): number => {
    if (mode === "nearest") return item.notVisitable ? 1 : 0;
    if (item.tier === "TOP") return 0;
    if (item.tier === "BOTTOM") return 2;
    return 1;
  };
  return [...items].sort((a, b) => {
    const tierDiff = rankTier(a) - rankTier(b);
    if (tierDiff !== 0) return tierDiff;
    if (mode === "nearest" && a.distanceKm !== b.distanceKm) {
      if (a.distanceKm === null) return 1;
      if (b.distanceKm === null) return -1;
      return a.distanceKm - b.distanceKm;
    }
    return compareQueueOrder(a, b);
  });
}

function parseJsonRows<T>(rows: { data: string }[]): T[] {
  return rows.map((r) => JSON.parse(r.data) as T);
}

function latestScoreForCase(caseRec: RawCase, scores: RawScore[]): RawScore | null {
  if (scores.length === 0) return null;
  if (caseRec.latest_score_id) {
    const exact = scores.find((s) => s.id === caseRec.latest_score_id);
    if (exact) return exact;
  }
  return [...scores].sort((a, b) => Date.parse(b.computed_at) - Date.parse(a.computed_at))[0];
}

export async function readAppClockAndDemo(): Promise<{ effectiveNowMs: number; demoMode: boolean }> {
  const db = await openDb();
  const metaRows = await db.getAllAsync<{ k: string; v: string }>(
    "SELECT k, v FROM meta WHERE k IN ('time_offset_ms', 'demo_mode')",
  );
  const meta = Object.fromEntries(metaRows.map((m) => [m.k, m.v]));
  const offset = Number(meta.time_offset_ms ?? 0);
  return {
    effectiveNowMs: Date.now() + (Number.isFinite(offset) ? offset : 0),
    demoMode: meta.demo_mode === "1",
  };
}

type BuildWorklistInput = {
  caseRec: RawCase;
  readOnly: boolean;
  borrower?: RawBorrower;
  loan?: RawLoan;
  activeAlloc?: RawAllocation;
  score: RawScore | null;
  promises: RawPromise[];
  tasks: RawTask[];
  unsentCount: number;
  brokenIds: Set<string>;
  effectiveNowMs: number;
};

function buildWorklistItem(input: BuildWorklistInput): WorklistItem {
  const {
    caseRec: c, readOnly, borrower, loan, activeAlloc, score,
    promises, tasks, unsentCount, brokenIds, effectiveNowMs,
  } = input;
  const todayIst = istDateIso(effectiveNowMs);
  const visitableFrom = activeAlloc?.visitable_from ?? null;
  const awaitingPostDate = Boolean(activeAlloc?.awaiting_post_date || (activeAlloc && !visitableFrom));
  const visitMs = visitableFrom ? Date.parse(visitableFrom) : NaN;
  const notVisitable = Boolean(activeAlloc && (awaitingPostDate || !visitableFrom || (Number.isFinite(visitMs) && visitMs > effectiveNowMs)));

  const openPromise = promises.find((p) => p.state === "CREATED") ?? null;
  const dueToday = !notVisitable && Boolean(openPromise && openPromise.due_date === todayIst);
  const hasOpenFollowUp = tasks.some(
    (t) => t.state === "OPEN" && (t.kind === "FOLLOW_UP_CALL" || t.kind === "FOLLOW_UP_REST"),
  );
  const hasBrokenPromise = promises.some((p) => p.state === "BROKEN");
  const brokenSinceSync = !notVisitable && (brokenIds.has(c.id) || (hasBrokenPromise && hasOpenFollowUp));
  const tier: "TOP" | "MIDDLE" | "BOTTOM" = notVisitable ? "BOTTOM" : dueToday || brokenSinceSync ? "TOP" : "MIDDLE";

  return {
    id: c.id,
    borrowerId: c.borrower_id,
    borrowerName: borrower?.name ?? c.id.slice(0, 8),
    pincode: borrower?.pincode ?? "",
    city: borrower?.city ?? null,
    state: borrower?.state ?? "",
    address: borrower?.address ?? null,
    preferredLanguage: borrower?.preferred_language ?? "en",
    loanAccountNo: loan?.loan_account_no ?? "XXXX",
    assetTag: c.asset_tag,
    dpd: c.dpd,
    overdueAmount: c.overdue_amount,
    pendingAmount: c.pending_amount ?? 0,
    status: c.status,
    defaultFlag: Boolean(c.default_flag),
    isSynthetic: Boolean(c.is_synthetic),
    scoreValue: score?.value ?? c.latest_score_value ?? null,
    scoreBand: score?.band ?? null,
    scoreSource: score?.source ?? null,
    modelVersion: score?.model_version ?? null,
    scoreReasons: score?.reasons ?? [],
    distanceKm: typeof c.distance_km === "number" ? c.distance_km : null,
    pinLat: typeof c.pin_lat === "number" ? c.pin_lat : null,
    pinLng: typeof c.pin_lng === "number" ? c.pin_lng : null,
    visitableFrom,
    awaitingPostDate,
    notVisitable,
    openPromiseDue: openPromise?.due_date ?? null,
    openPromiseAmount: openPromise?.amount ?? null,
    dueToday,
    brokenSinceSync,
    // Partly kept promise: the agent follows up on the rest (R11-BR5). It does not change the order (R05-BR3).
    followUpRest: tasks.some((t) => t.state === "OPEN" && t.kind === "FOLLOW_UP_REST"),
    unsentCount,
    readOnly,
    reassignedAt: c.reassigned_at ?? null,
    tier,
  };
}

/** Load and sort all in-scope cases on M02 from the encrypted local SQLite store. */
export async function readWorklist(mode: SortMode): Promise<{ items: WorklistItem[]; effectiveNowMs: number; demoMode: boolean }> {
  const db = await openDb();
  const [clockAndDemo, brokenRow, recordRows, outboxRows] = await Promise.all([
    readAppClockAndDemo(),
    db.getFirstAsync<{ v: string }>("SELECT v FROM meta WHERE k = 'broken_since_sync'"),
    db.getAllAsync<{ tbl: string; id: string; case_id: string | null; data: string; read_only: number }>(
      "SELECT tbl, id, case_id, data, read_only FROM records WHERE tbl IN ('cases', 'borrowers', 'loan_accounts', 'allocations', 'scores', 'promises', 'agent_tasks')",
    ),
    db.getAllAsync<{ case_id: string; n: number }>(
      "SELECT case_id, count(*) AS n FROM outbox WHERE status IN ('PENDING', 'SENDING') GROUP BY case_id",
    ),
  ]);
  const brokenIds = new Set<string>(brokenRow ? (JSON.parse(brokenRow.v) as string[]) : []);
  const unsentByCase = new Map(outboxRows.map((o) => [o.case_id, o.n]));
  const borrowersById = new Map<string, RawBorrower>();
  const loansByCase = new Map<string, RawLoan>();
  const activeAllocByCase = new Map<string, RawAllocation>();
  const scoresByCase = new Map<string, RawScore[]>();
  const promisesByCase = new Map<string, RawPromise[]>();
  const tasksByCase = new Map<string, RawTask[]>();
  const caseRows: { rec: RawCase; readOnly: boolean }[] = [];

  for (const row of recordRows) {
    const parsed = JSON.parse(row.data);
    if (row.tbl === "cases") caseRows.push({ rec: parsed as RawCase, readOnly: row.read_only === 1 });
    else if (row.tbl === "borrowers") borrowersById.set(row.id, parsed as RawBorrower);
    else if (row.tbl === "loan_accounts" && row.case_id) loansByCase.set(row.case_id, parsed as RawLoan);
    else if (row.tbl === "allocations" && row.case_id) {
      const al = parsed as RawAllocation;
      if (al.state === "ACTIVE" && al.is_mine !== false) activeAllocByCase.set(row.case_id, al);
    } else if (row.tbl === "scores" && row.case_id) {
      const list = scoresByCase.get(row.case_id) ?? [];
      list.push(parsed as RawScore);
      scoresByCase.set(row.case_id, list);
    } else if (row.tbl === "promises" && row.case_id) {
      const list = promisesByCase.get(row.case_id) ?? [];
      list.push(parsed as RawPromise);
      promisesByCase.set(row.case_id, list);
    } else if (row.tbl === "agent_tasks" && row.case_id) {
      const list = tasksByCase.get(row.case_id) ?? [];
      list.push(parsed as RawTask);
      tasksByCase.set(row.case_id, list);
    }
  }

  const items = caseRows.map(({ rec, readOnly }) =>
    buildWorklistItem({
      caseRec: rec,
      readOnly,
      borrower: borrowersById.get(rec.borrower_id),
      loan: loansByCase.get(rec.id),
      activeAlloc: activeAllocByCase.get(rec.id),
      score: latestScoreForCase(rec, scoresByCase.get(rec.id) ?? []),
      promises: promisesByCase.get(rec.id) ?? [],
      tasks: tasksByCase.get(rec.id) ?? [],
      unsentCount: unsentByCase.get(rec.id) ?? 0,
      brokenIds,
      effectiveNowMs: clockAndDemo.effectiveNowMs,
    }),
  );

  return { items: sortWorklist(items, mode), ...clockAndDemo };
}

/** Load one full case for M03 with split amounts, 3 reasons, newest-first timeline, and CR gates. */
export async function readCaseDetail(caseId: string): Promise<CaseDetailData | null> {
  const db = await openDb();
  const caseRow = await db.getFirstAsync<{ data: string; read_only: number }>(
    "SELECT data, read_only FROM records WHERE tbl = 'cases' AND id = ?",
    caseId,
  );
  if (!caseRow) return null;
  const c = JSON.parse(caseRow.data) as RawCase;
  const readOnly = caseRow.read_only === 1;

  const [clockAndDemo, brokenRow, farKmRow, cashLimitRow, paymentRows, caseRecords, borrowerRow, globalRows, unsentRows, agentProfile] = await Promise.all([
    readAppClockAndDemo(),
    db.getFirstAsync<{ v: string }>("SELECT v FROM meta WHERE k = 'broken_since_sync'"),
    db.getFirstAsync<{ v: string }>("SELECT v FROM meta WHERE k = 'far_visit_km'"),
    db.getFirstAsync<{ v: string }>("SELECT v FROM meta WHERE k = 'cash_limit'"),
    db.getAllAsync<{ data: string; case_data: string }>(
      "SELECT p.data, c.data AS case_data FROM records p JOIN records c ON c.tbl = 'cases' AND c.id = p.case_id WHERE p.tbl = 'payments'",
    ),
    db.getAllAsync<{ tbl: string; data: string }>("SELECT tbl, data FROM records WHERE case_id = ? AND tbl <> 'cases'", caseId),
    db.getFirstAsync<{ data: string }>("SELECT data FROM records WHERE tbl = 'borrowers' AND id = ?", c.borrower_id),
    db.getAllAsync<{ tbl: string; data: string }>("SELECT tbl, data FROM records WHERE tbl IN ('portfolios', 'portfolio_rules', 'mfi_meetings')"),
    db.getAllAsync<{ client_uuid: string }>(
      "SELECT client_uuid FROM outbox WHERE case_id = ? AND status IN ('PENDING', 'SENDING')",
      caseId,
    ),
    readAgentProfile(),
  ]);
  const parsedFarKm = farKmRow ? Number(farKmRow.v) : 5;
  // The limit is for one borrower, so cash on the other loans of the borrower counts too (CR-19).
  const borrowerPayments = paymentRows
    .filter((r) => (JSON.parse(r.case_data) as RawCase).borrower_id === c.borrower_id)
    .map((r) => JSON.parse(r.data) as RawPayment);
  const farVisitKm = Number.isFinite(parsedFarKm) && parsedFarKm > 0 ? parsedFarKm : 5;

  const brokenIds = new Set<string>(brokenRow ? (JSON.parse(brokenRow.v) as string[]) : []);
  const byTbl = (tbl: string) => parseJsonRows<Record<string, unknown>>(caseRecords.filter((r) => r.tbl === tbl));
  const borrower = borrowerRow ? (JSON.parse(borrowerRow.data) as RawBorrower) : undefined;
  const loan = (byTbl("loan_accounts") as unknown as RawLoan[])[0];
  const allocs = byTbl("allocations") as unknown as RawAllocation[];
  const activeAlloc = allocs.find((a) => a.state === "ACTIVE" && a.is_mine !== false);
  const scores = byTbl("scores") as unknown as RawScore[];
  const promises = byTbl("promises") as unknown as RawPromise[];
  const disputes = byTbl("disputes") as unknown as RawDispute[];
  const payments = byTbl("payments") as unknown as RawPayment[];
  const attempts = byTbl("contact_attempts") as unknown as RawAttempt[];
  const outcomes = byTbl("contact_outcomes") as unknown as RawOutcome[];
  const tasks = byTbl("agent_tasks") as unknown as RawTask[];
  const visits = byTbl("visits") as unknown as RawVisit[];
  const notes = byTbl("notes") as unknown as RawNote[];

  const portfolios = parseJsonRows<RawPortfolio>(globalRows.filter((r) => r.tbl === "portfolios"));
  const rules = parseJsonRows<RawRule>(globalRows.filter((r) => r.tbl === "portfolio_rules"));
  const mfiMeetings = parseJsonRows<RawMfiMeeting>(globalRows.filter((r) => r.tbl === "mfi_meetings"))
    .filter((m) => m.borrower_id === c.borrower_id);
  const portfolio = portfolios.find((p) => p.id === c.portfolio_id) ?? null;
  const windowRule = rules.find((r) => r.portfolio_id === c.portfolio_id && r.kind === "CONTACT_WINDOW");
  const mfiGateRule = rules.find((r) => r.portfolio_id === c.portfolio_id && r.kind === "MFI_MEETING_GATE");
  const contactWindow = {
    start: typeof windowRule?.params.start === "string" ? windowRule.params.start : portfolio?.product === "MFI" ? "09:00" : "08:00",
    end: typeof windowRule?.params.end === "string" ? windowRule.params.end : portfolio?.product === "MFI" ? "18:00" : "19:00",
  };
  const isMfiPortfolio = Boolean(
    typeof mfiGateRule?.params.enabled === "boolean" ? mfiGateRule.params.enabled : portfolio?.product === "MFI",
  );
  const missedMfiStreak = countConsecutiveMissedMeetings(mfiMeetings);
  const mfiGateBlocked = isMfiPortfolio && missedMfiStreak < 2;

  const unsentIds = new Set(unsentRows.map((u) => u.client_uuid));
  const item = buildWorklistItem({
    caseRec: c,
    readOnly,
    borrower,
    loan,
    activeAlloc,
    score: latestScoreForCase(c, scores),
    promises,
    tasks,
    unsentCount: unsentIds.size,
    brokenIds,
    effectiveNowMs: clockAndDemo.effectiveNowMs,
  });

  const hhmmNow = istHhMm(clockAndDemo.effectiveNowMs);
  const outsideWindow = !(hhmmNow >= contactWindow.start && hhmmNow < contactWindow.end);
  const conductDisputeOpen = disputes.some((d) => d.state === "OPEN" && d.type === "AGENT_CONDUCT");
  const anyDisputeOpen = disputes.some((d) => d.state === "OPEN");
  const tamilNaduWarning = (borrower?.state ?? "").trim().toLowerCase() === "tamil nadu";
  const graceDaysLeft = graceDaysRemainingWithin30d(agentProfile, clockAndDemo.effectiveNowMs);
  const warnings = collectPhoneWarnings({ borrowerState: borrower?.state ?? "", graceDaysLeft });
  const isTerminal = c.status === "PAID" || c.status === "CLOSED";

  const entries: TimelineEntry[] = [];
  const stamp = (iso: string | null | undefined) => {
    const ms = iso ? Date.parse(iso) : NaN;
    return { atMs: Number.isFinite(ms) ? ms : 0, timestampIso: iso ?? "" };
  };

  for (const raw of outcomes) {
    entries.push({ id: raw.id, ...stamp(raw.received_at ?? raw.created_at), kind: "outcome", raw, pendingSync: unsentIds.has(raw.id) });
  }
  for (const raw of attempts) {
    entries.push({ id: raw.id, ...stamp(raw.sent_at ?? raw.created_at), kind: "attempt", raw, pendingSync: unsentIds.has(raw.id) });
  }
  for (const raw of promises) {
    entries.push({ id: raw.id, ...stamp(raw.judged_at ?? raw.created_at), kind: "promise", raw, pendingSync: unsentIds.has(raw.id) });
  }
  for (const raw of disputes) {
    entries.push({ id: raw.id, ...stamp(raw.updated_at ?? raw.created_at), kind: "dispute", raw, pendingSync: unsentIds.has(raw.id) });
  }
  for (const raw of payments) {
    entries.push({ id: raw.id, ...stamp(raw.confirmed_at ?? raw.collected_at ?? raw.created_at), kind: "payment", raw, pendingSync: unsentIds.has(raw.id) });
  }
  for (const raw of allocs) {
    const iso = raw.state === "ENDED" ? (raw.ended_at ?? raw.confirmed_at) : raw.confirmed_at;
    if (iso) entries.push({ id: `${raw.id}-${raw.state}`, ...stamp(iso), kind: "allocation", raw, pendingSync: false });
  }
  for (const raw of tasks) {
    entries.push({ id: raw.id, ...stamp(raw.created_at), kind: "task", raw, pendingSync: unsentIds.has(raw.id) });
  }
  for (const raw of visits) {
    entries.push({
      id: raw.id,
      ...stamp(raw.gps_time ?? raw.device_time ?? raw.received_at ?? raw.created_at),
      kind: "visit",
      raw,
      pendingSync: unsentIds.has(raw.id),
    });
  }
  for (const raw of mfiMeetings) {
    entries.push({
      id: raw.id,
      ...stamp(raw.gps_time ?? raw.device_time ?? raw.created_at ?? `${raw.meeting_date}T09:00:00+05:30`),
      kind: "mfi_meeting",
      raw,
      pendingSync: unsentIds.has(raw.id),
    });
  }
  for (const raw of notes) {
    entries.push({ id: raw.id, ...stamp(raw.captured_at), kind: "note", raw, pendingSync: unsentIds.has(raw.id) });
  }
  const recentVisitAt = recentCheckInWithinCooldown(visits, clockAndDemo.effectiveNowMs);

  entries.sort((a, b) => (b.atMs !== a.atMs ? b.atMs - a.atMs : b.id > a.id ? 1 : -1));

  return {
    item,
    loan: {
      last4: loan?.loan_account_no.slice(-4) ?? "",
      emiAmount: loan?.emi_amount ?? 0,
      overduePrincipal: loan?.overdue_principal ?? c.overdue_amount,
      overdueInterest: loan?.overdue_interest ?? 0,
      penalCharges: loan?.penal_charges ?? 0,
      penalReason: loan?.penal_reason ?? null,
      oldestUnpaidDueDate: loan?.oldest_unpaid_due_date ?? "",
      missedEmis: loan?.missed_emis ?? null,
    },
    borrower: {
      name: borrower?.name ?? item.borrowerName,
      email: borrower?.email ?? null,
      address: borrower?.address ?? null,
      pincode: borrower?.pincode ?? "",
      city: borrower?.city ?? null,
      state: borrower?.state ?? "",
      preferredLanguage: borrower?.preferred_language ?? "en",
      sentimentBand: borrower?.sentiment_band ?? null,
      sentimentSignals: borrower?.sentiment_signals ?? [],
    },
    portfolio,
    contactWindow,
    farVisitKm,
    cashLimit: cashLimitRow ? Number(cashLimitRow.v) : STATUTORY_CASH_LIMIT,
    cashToday: cashTakenToday(borrowerPayments, clockAndDemo.effectiveNowMs),
    recentVisitAt,
    mfiMeetings,
    warnings,
    graceDaysLeft,
    compliance: {
      outsideWindow,
      notVisitable: item.notVisitable,
      awaitingPostDate: item.awaitingPostDate,
      conductDisputeOpen,
      anyDisputeOpen,
      tamilNaduWarning,
      isMfiPortfolio,
      missedMfiStreak,
      mfiGateBlocked,
      isTerminal,
      canContact: !readOnly && !isTerminal && !conductDisputeOpen && !item.notVisitable && !outsideWindow,
      canCheckIn: !readOnly && !isTerminal && !conductDisputeOpen && !item.notVisitable && !outsideWindow && !mfiGateBlocked,
      canAct: !readOnly && !isTerminal,
    },
    paymentLinks: byTbl("payment_links") as unknown as PaymentLink[],
    timeline: entries,
    ...clockAndDemo,
  };
}

/** Load the agent's offline ID card and CR-17 authorisation letter fields (M14). */
export async function readAgentProfile(): Promise<AgentProfileData | null> {
  const db = await openDb();
  const row = await db.getFirstAsync<{ data: string }>("SELECT data FROM records WHERE tbl = 'agent_profile' LIMIT 1");
  return row ? (JSON.parse(row.data) as AgentProfileData) : null;
}

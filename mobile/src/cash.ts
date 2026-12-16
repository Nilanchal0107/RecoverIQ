// Cash rules that the phone can check with no network (R09-BR3, R09-BR4, CR-19). No imports: node tests run this file.

const IST_OFFSET_MS = 330 * 60_000;
/** Paise. The phone uses it until the first sync brings the limit of the lender. */
export const STATUTORY_CASH_LIMIT = 20_000_000;

export type CashRecord = { source: string; state: string; amount: number; collected_at?: string | null };

const istDay = (ms: number) => new Date(ms + IST_OFFSET_MS).toISOString().slice(0, 10);

/** The cash of one borrower on this day in India, in paise. Rejected cash does not count: the agent records it again. */
export function cashTakenToday(payments: CashRecord[], nowMs: number): number {
  const today = istDay(nowMs);
  return payments
    .filter((p) => p.source === "CASH" && p.state !== "REJECTED" && p.collected_at && istDay(Date.parse(p.collected_at)) === today)
    .reduce((sum, p) => sum + p.amount, 0);
}

/** Why the agent must not take this cash, or null. The server checks again with the cash of all the agents. */
export function cashRefusal(input: { amount: number; overdue: number; limit: number; takenToday: number }): "RANGE" | "LIMIT" | null {
  if (!(input.amount > 0) || input.amount > input.overdue) return "RANGE";
  return input.takenToday + input.amount >= input.limit ? "LIMIT" : null;
}

/** "1,500.50" gives 150050 paise. Other text gives NaN. */
export function parseRupees(text: string): number {
  const clean = text.trim().replace(/,/g, "");
  return /^\d+(\.\d{1,2})?$/.test(clean) ? Math.round(Number(clean) * 100) : NaN;
}

/** The server makes the same number from the same UUID (R09-BR4; `provisional_number` in receipts_service.py). */
export function provisionalNumber(clientUuid: string): string {
  return `PROV-${clientUuid.replace(/-/g, "").slice(0, 12).toUpperCase()}`;
}

/** Pure types and anonymisation/formatting helpers for M13 My Progress (`R13-AC5`, `R13-AC6`). */

export type ProgressPeriod = "CURRENT" | "LAST_MONTH";

export type ProgressSpreadItem = {
  score: number;
  ranked: boolean;
  is_me: boolean;
};

export type ProgressTrendItem = {
  label: string;
  as_of_date: string;
  fair_score: number;
  confirmed_amount_paise: number;
  counted_cases: number;
};

export type AgentProgressPayload = {
  period: ProgressPeriod;
  from_date: string;
  to_date: string;
  weights_version: number;
  min_cases_for_rank: number;
  total_ranked: number;
  is_synthetic: boolean;
  demo_mode: boolean;
  view: "AGENT";
  me: {
    agent_id: string;
    branch_id: string;
    branch_name: string;
    fair_score: number;
    counted_cases: number;
    total_allocated_cases: number;
    ranked: boolean;
    rank: number | null;
    total_ranked: number;
    rank_label: string;
    violation_count: number;
    dispute_count: number;
    confirmed_amount_paise: number;
    promise_kept_rate: number | null;
    promise_kept: number;
    promise_total: number;
    verified_visits: number;
    contacts_per_case: number;
  };
  score_spread: ProgressSpreadItem[];
  weekly_trend: ProgressTrendItem[];
};

export type AgentProgressEvents = {
  weights_version: number;
  payments: {
    id: string;
    case_id: string;
    loan_account_last4: string;
    source: string;
    applied_paise: number;
    confirmed_at: string;
    audit_hash: string | null;
  }[];
  penalties: {
    kind: string;
    entity: string;
    entity_id: string;
    case_id: string;
    loan_account_last4: string;
    rule_ids: string[];
    points: number;
    occurred_at: string;
    audit_hash: string | null;
  }[];
};

export type CachedProgress = {
  progress: AgentProgressPayload;
  events: AgentProgressEvents | null;
  cachedAt: string;
};

/** Format rank label; ranked agents see "k of n" while <5 counted cases show unranked (`R13-AC5`, `R13-AC6`). */
export function formatProgressRank(
  me: Pick<AgentProgressPayload["me"], "ranked" | "rank" | "total_ranked" | "rank_label">,
  unrankedText: string,
): string {
  if (!me.ranked || me.rank === null) return unrankedText;
  return `${me.rank} of ${me.total_ranked}`;
}

/** Format promise kept rate percentage or dash cleanly when no judged promises exist yet. */
export function formatPromiseRate(kept: number, total: number): string {
  if (total <= 0) return "—";
  return `${Math.round((kept / total) * 100)}% (${kept}/${total})`;
}

-- TK-23: W02 Dashboards and W13/M13 Agent Leaderboard (R12-BR1 to BR4, R13-BR1 to BR6).
-- Snapshots overdue amount and asset tag when an allocation becomes ACTIVE so Fair Score R13-BR1 uses the
-- exact exposure and difficulty weight at allocation, plus covering indexes for read-only dashboard/board queries.

ALTER TABLE allocation
  ADD COLUMN overdue_at_allocation bigint CHECK (overdue_at_allocation IS NULL OR overdue_at_allocation >= 0),
  ADD COLUMN asset_tag_at_allocation text CHECK (
    asset_tag_at_allocation IS NULL OR asset_tag_at_allocation IN ('STANDARD', 'SMA_0', 'SMA_1', 'SMA_2', 'NPA')
  );

UPDATE allocation a
SET overdue_at_allocation = c.overdue_amount + COALESCE((
      SELECT SUM(p.amount)
      FROM payment p
      WHERE p.case_id = a.case_id
        AND p.lender_id = a.lender_id
        AND p.state = 'CONFIRMED'
        AND p.confirmed_at >= a.confirmed_at
    ), 0),
    asset_tag_at_allocation = c.asset_tag
FROM collection_case c
WHERE c.id = a.case_id
  AND c.lender_id = a.lender_id
  AND a.state IN ('ACTIVE', 'ENDED')
  AND a.overdue_at_allocation IS NULL;

CREATE INDEX payment_confirmed_lender_idx
  ON payment (lender_id, confirmed_at DESC)
  WHERE state = 'CONFIRMED' AND deleted_at IS NULL;

CREATE INDEX payment_credited_agent_idx
  ON payment (lender_id, credited_agent_id, confirmed_at DESC)
  WHERE state = 'CONFIRMED' AND deleted_at IS NULL;

CREATE INDEX allocation_agent_period_idx
  ON allocation (lender_id, agent_id, state, confirmed_at)
  WHERE state IN ('ACTIVE', 'ENDED');

CREATE INDEX visit_lender_received_idx
  ON visit (lender_id, received_at DESC)
  WHERE deleted_at IS NULL;

CREATE INDEX contact_attempt_lender_created_idx
  ON contact_attempt (lender_id, kind, created_at DESC);

CREATE INDEX dispute_resolved_conduct_idx
  ON dispute (lender_id, resolved_at DESC)
  WHERE type = 'AGENT_CONDUCT' AND state = 'RESOLVED_FOR_BORROWER' AND deleted_at IS NULL;

-- TK-06: E24 DefaultRule, E14 PromiseToPay, E16 Payment, E19 Dispute, E20 Escalation
-- (Data Model §3; R01-BR6, R18-BR1 to R18-BR5, R21-BR1 to R21-BR10).
-- Every foreign key between tenant rows includes lender_id (R22-BR3).

ALTER TABLE collection_case
  ADD CONSTRAINT collection_case_id_lender_unique UNIQUE (id, lender_id);

CREATE INDEX collection_case_open_lender_idx
  ON collection_case (lender_id, status)
  WHERE status IN ('OPEN', 'IN_PROGRESS', 'PTP', 'DISPUTED');

-- E24 DefaultRule (R18-BR4): one active version per portfolio; created_by is NULL only for seeded v1 rules.
CREATE TABLE default_rule (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  portfolio_id uuid NOT NULL,
  version int NOT NULL CHECK (version > 0),
  params jsonb NOT NULL,
  preview jsonb NOT NULL DEFAULT '{"would_set": 0, "would_clear": 0, "would_move_to_field": 0}'::jsonb,
  active boolean NOT NULL DEFAULT true,
  created_by uuid REFERENCES app_user,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (portfolio_id, version),
  UNIQUE (id, lender_id),
  FOREIGN KEY (portfolio_id, lender_id) REFERENCES portfolio (id, lender_id)
);
CREATE UNIQUE INDEX default_rule_active_portfolio_idx
  ON default_rule (portfolio_id) WHERE active;
CREATE TRIGGER default_rule_updated_at
  BEFORE UPDATE ON default_rule FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Backfill v1 default rules for existing portfolios and attach existing cases if any.
INSERT INTO default_rule (lender_id, portfolio_id, version, params, active, created_by)
SELECT p.lender_id,
       p.id,
       1,
       '{"missed_emis_gte": {"on": true, "value": 3}, "dpd_gt": {"on": true, "value": 90}, "overdue_amount_gte": {"on": false, "value": null}}'::jsonb,
       true,
       NULL
FROM portfolio p
WHERE NOT EXISTS (
  SELECT 1 FROM default_rule dr WHERE dr.portfolio_id = p.id
);

UPDATE collection_case c
SET default_rule_version_id = dr.id
FROM default_rule dr
WHERE dr.portfolio_id = c.portfolio_id
  AND dr.active
  AND c.default_rule_version_id IS NULL;

ALTER TABLE collection_case
  ADD CONSTRAINT collection_case_default_rule_fk
  FOREIGN KEY (default_rule_version_id, lender_id) REFERENCES default_rule (id, lender_id);

-- E14 PromiseToPay (R11-BR1 to R11-BR4; Data Model §3).
CREATE TABLE promise_to_pay (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  case_id uuid NOT NULL,
  amount bigint NOT NULL CHECK (amount > 0),
  due_date date NOT NULL,
  deadline_at timestamptz NOT NULL,
  borrower_words text,
  state text NOT NULL CHECK (state IN ('CREATED', 'KEPT', 'PARTIALLY_KEPT', 'BROKEN', 'CANCELLED')),
  created_by uuid NOT NULL REFERENCES app_user,
  replaced_by_id uuid,
  counted_amount bigint NOT NULL DEFAULT 0 CHECK (counted_amount >= 0),
  judged_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  UNIQUE (id, lender_id),
  FOREIGN KEY (replaced_by_id, lender_id) REFERENCES promise_to_pay (id, lender_id),
  FOREIGN KEY (case_id, lender_id) REFERENCES collection_case (id, lender_id)
);
CREATE UNIQUE INDEX promise_to_pay_one_open_idx
  ON promise_to_pay (case_id) WHERE state = 'CREATED';
CREATE INDEX promise_to_pay_breach_idx
  ON promise_to_pay (state, deadline_at);
CREATE TRIGGER promise_to_pay_updated_at
  BEFORE UPDATE ON promise_to_pay FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- E16 Payment (R09-BR3, R10-BR1 to R10-BR5; payment_link_id FK arrives with E15 in TK-18).
CREATE TABLE payment (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  case_id uuid NOT NULL,
  borrower_id uuid NOT NULL,
  source text NOT NULL CHECK (source IN ('WEBHOOK', 'POLL', 'CASH')),
  amount bigint NOT NULL CHECK (amount > 0),
  state text NOT NULL CHECK (state IN ('PROVISIONAL', 'CONFIRMED', 'REJECTED')),
  gateway_payment_id text UNIQUE,
  payment_link_id uuid,
  credited_agent_id uuid REFERENCES app_user,
  collected_at timestamptz,
  gps_time timestamptz,
  lat numeric,
  lng numeric,
  accuracy_m numeric,
  sync_result text CHECK (sync_result IN ('APPLIED', 'FLAGGED_VIOLATION')),
  deposit_due_at timestamptz,
  bank_ref text,
  decided_by uuid REFERENCES app_user,
  decided_at timestamptz,
  reject_reason text,
  confirmed_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  CHECK (state <> 'CONFIRMED' OR confirmed_at IS NOT NULL),
  CHECK (source <> 'CASH' OR sync_result IS NOT NULL),
  CHECK (source = 'CASH' OR gateway_payment_id IS NOT NULL),
  FOREIGN KEY (case_id, lender_id) REFERENCES collection_case (id, lender_id),
  FOREIGN KEY (borrower_id, lender_id) REFERENCES borrower (id, lender_id)
);
CREATE INDEX payment_case_state_idx
  ON payment (case_id, state);
CREATE INDEX payment_deposit_due_idx
  ON payment (state, deposit_due_at);
CREATE TRIGGER payment_updated_at
  BEFORE UPDATE ON payment FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- E19 Dispute (R11-BR7, R11-BR8; Data Model §3).
CREATE TABLE dispute (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  case_id uuid NOT NULL,
  type text NOT NULL CHECK (type IN ('PAID_CLAIM', 'AMOUNT_WRONG', 'NOT_MY_LOAN', 'AGENT_CONDUCT', 'OTHER')),
  note text,
  raised_by uuid NOT NULL REFERENCES app_user,
  owner_user_id uuid NOT NULL REFERENCES app_user,
  level text NOT NULL CHECK (level IN ('L2', 'L1')),
  state text NOT NULL CHECK (state IN ('OPEN', 'RESOLVED_FOR_BORROWER', 'RESOLVED_FOR_LENDER')),
  due_at timestamptz NOT NULL,
  resolution_note text,
  resolved_by uuid REFERENCES app_user,
  resolved_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  CHECK (type <> 'OTHER' OR note IS NOT NULL),
  CHECK (state = 'OPEN' OR (resolution_note IS NOT NULL AND resolved_by IS NOT NULL AND resolved_at IS NOT NULL)),
  FOREIGN KEY (case_id, lender_id) REFERENCES collection_case (id, lender_id)
);
CREATE INDEX dispute_case_state_idx
  ON dispute (case_id, state);
CREATE INDEX dispute_ageing_idx
  ON dispute (state, due_at);
CREATE TRIGGER dispute_updated_at
  BEFORE UPDATE ON dispute FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- E20 Escalation (R01-BR6 CURE_HELD, R11-BR5, R11-BR6; Data Model §3).
CREATE TABLE escalation (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  case_id uuid NOT NULL,
  cause text NOT NULL CHECK (cause IN (
    'PTP_BROKEN_REPEAT', 'TASK_OVERDUE', 'LATE_VIOLATION', 'FLAGGED_VISIT',
    'DEPOSIT_OVERDUE', 'DEPOSIT_REJECTED', 'CURE_HELD'
  )),
  source_entity text,
  source_id uuid,
  owner_user_id uuid NOT NULL REFERENCES app_user,
  level text NOT NULL CHECK (level IN ('L2', 'L1')),
  next_action text NOT NULL,
  due_at timestamptz NOT NULL,
  state text NOT NULL CHECK (state IN ('OPEN', 'ACTIONED', 'CLOSED')),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (case_id, lender_id) REFERENCES collection_case (id, lender_id)
);
CREATE INDEX escalation_case_state_idx
  ON escalation (case_id, state);
CREATE INDEX escalation_ageing_idx
  ON escalation (state, due_at);
CREATE TRIGGER escalation_updated_at
  BEFORE UPDATE ON escalation FOR EACH ROW EXECUTE FUNCTION set_updated_at();

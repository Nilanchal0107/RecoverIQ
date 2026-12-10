-- TK-07: E25 ModelVersion, E9 Score, E33 ContactOutcome, E42 EventOutbox, and queue index
-- (Data Model §3, §4; Event Catalogue §1; R02-BR1 to R02-BR8, R21-BR7).
-- Every foreign key between tenant rows includes lender_id (R22-BR3).

-- E25 ModelVersion / LearningProposal (R02-BR2, R02-BR8, R14-BR4, R14-BR5).
CREATE TABLE model_version (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  portfolio_id uuid NOT NULL,
  kind text NOT NULL CHECK (kind IN ('SCORECARD', 'V2_MODEL', 'TRACK_THRESHOLD')),
  version int NOT NULL CHECK (version > 0),
  params jsonb NOT NULL,
  origin text NOT NULL CHECK (origin IN ('LEARNING_JOB', 'HAND_DRAFT', 'SEED')),
  state text NOT NULL CHECK (state IN ('PROPOSED', 'APPROVED', 'ACTIVE', 'REJECTED', 'EXPIRED', 'RETIRED')),
  metrics jsonb,
  change_sentences jsonb,
  impact jsonb,
  fairness jsonb,
  drafted_by uuid REFERENCES app_user,
  decided_by uuid REFERENCES app_user,
  decision_reason text,
  expires_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (portfolio_id, kind, version),
  UNIQUE (id, lender_id),
  FOREIGN KEY (portfolio_id, lender_id) REFERENCES portfolio (id, lender_id)
);
CREATE UNIQUE INDEX model_version_active_idx
  ON model_version (portfolio_id, kind) WHERE state = 'ACTIVE';
CREATE TRIGGER model_version_updated_at
  BEFORE UPDATE ON model_version FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Backfill v1 SCORECARD weights as data for existing portfolios (R02-BR2).
INSERT INTO model_version (lender_id, portfolio_id, kind, version, params, origin, state)
SELECT p.lender_id,
       p.id,
       'SCORECARD',
       1,
       '{
         "dpd_tiers": [
           {"min": 1, "max": 30, "points": 10},
           {"min": 31, "max": 60, "points": 20},
           {"min": 61, "max": 90, "points": 30},
           {"min": 91, "max": null, "points": 40}
         ],
         "bounce_per_item": 5,
         "bounce_max": 15,
         "missed_per_item": 5,
         "missed_max": 15,
         "broken_ptp_per_item": 10,
         "broken_ptp_max": 20,
         "kept_ptp_deduction": 10,
         "no_answer_14d_points": 10
       }'::jsonb,
       'SEED',
       'ACTIVE'
FROM portfolio p
WHERE NOT EXISTS (
  SELECT 1 FROM model_version mv
  WHERE mv.portfolio_id = p.id AND mv.kind = 'SCORECARD'
);

-- E9 Score (R02-BR4 to R02-BR8; Data Model §3, §4). Append-only history; case points to latest.
CREATE TABLE score (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  case_id uuid NOT NULL,
  value smallint NOT NULL CHECK (value BETWEEN 0 AND 100),
  band text NOT NULL CHECK (band IN ('HIGH', 'MEDIUM', 'LOW')),
  reasons jsonb NOT NULL CHECK (
    jsonb_typeof(reasons) = 'array'
    AND jsonb_array_length(reasons) <= 3
    AND (value = 0 OR jsonb_array_length(reasons) >= 1)
  ),
  model_version_id uuid NOT NULL,
  source text NOT NULL CHECK (source IN ('RULES', 'AI')),
  trigger text NOT NULL CHECK (trigger IN (
    'INTAKE', 'PAYMENT_CONFIRMED', 'PROMISE_CREATED', 'PROMISE_KEPT', 'PROMISE_BROKEN',
    'CONTACT_OUTCOME', 'VISIT_LOGGED', 'NIGHTLY_AGEING', 'MODEL_ACTIVATED', 'MANUAL'
  )),
  computed_at timestamptz NOT NULL DEFAULT now(),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  UNIQUE (id, lender_id),
  FOREIGN KEY (case_id, lender_id) REFERENCES collection_case (id, lender_id),
  FOREIGN KEY (model_version_id, lender_id) REFERENCES model_version (id, lender_id)
);
CREATE INDEX score_case_computed_idx
  ON score (case_id, computed_at DESC, created_at DESC);
CREATE TRIGGER score_updated_at
  BEFORE UPDATE ON score FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE collection_case
  ADD COLUMN latest_score_value smallint,
  ADD CONSTRAINT collection_case_latest_score_fk
    FOREIGN KEY (latest_score_id, lender_id) REFERENCES score (id, lender_id);

-- Queue indexes for < 2 s p95 at 50,000 cases (Data Model §4; R02-BR7, R22-BR1).
CREATE INDEX collection_case_queue_lender_idx
  ON collection_case (lender_id, latest_score_value DESC NULLS LAST, dpd DESC, overdue_amount DESC, id DESC)
  WHERE status IN ('OPEN', 'IN_PROGRESS', 'PTP', 'DISPUTED');

CREATE INDEX collection_case_queue_branch_idx
  ON collection_case (lender_id, branch_id, latest_score_value DESC NULLS LAST, dpd DESC, overdue_amount DESC, id DESC)
  WHERE status IN ('OPEN', 'IN_PROGRESS', 'PTP', 'DISPUTED');

-- E33 ContactOutcome (R02-BR2 answered contact in 14 days, R05-BR7; contact_attempt_id/visit_id FKs arrive later).
CREATE TABLE contact_outcome (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  case_id uuid NOT NULL,
  agent_id uuid NOT NULL REFERENCES app_user,
  contact_attempt_id uuid,
  visit_id uuid,
  who_reached text NOT NULL CHECK (who_reached IN (
    'BORROWER', 'GUARANTOR', 'OTHER_PERSON', 'NO_ANSWER', 'UNREACHABLE',
    'WRONG_NUMBER', 'NOBODY_HOME', 'ADDRESS_NOT_FOUND', 'SHIFTED'
  )),
  result text CHECK (result IN (
    'PROMISED', 'PAID_NOW', 'CLAIMS_PAID', 'DISPUTE', 'CALLBACK', 'REFUSED', 'HARDSHIP'
  )),
  callback_at timestamptz,
  note text,
  device_time timestamptz,
  gps_time timestamptz,
  received_at timestamptz NOT NULL DEFAULT now(),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  CHECK ((contact_attempt_id IS NOT NULL) <> (visit_id IS NOT NULL)),
  CHECK (who_reached IN ('BORROWER', 'GUARANTOR') OR result IS NULL),
  CHECK (result IS DISTINCT FROM 'CALLBACK' OR callback_at IS NOT NULL),
  CHECK (result IS DISTINCT FROM 'HARDSHIP' OR note IS NOT NULL),
  FOREIGN KEY (case_id, lender_id) REFERENCES collection_case (id, lender_id)
);
CREATE INDEX contact_outcome_case_idx
  ON contact_outcome (case_id, received_at DESC);
CREATE TRIGGER contact_outcome_updated_at
  BEFORE UPDATE ON contact_outcome FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- E42 EventOutbox + after-commit NOTIFY (Event Catalogue §1; R21-BR7).
CREATE TABLE event_outbox (
  seq bigserial PRIMARY KEY,
  event_id uuid NOT NULL UNIQUE DEFAULT gen_random_uuid(),
  type text NOT NULL,
  schema_version int NOT NULL DEFAULT 1,
  lender_id uuid NOT NULL REFERENCES lender,
  entity text NOT NULL,
  entity_id uuid NOT NULL,
  case_id uuid,
  case_version int,
  actor_id uuid NOT NULL,
  actor_role text NOT NULL CHECK (actor_role IN ('AGENT', 'L2', 'L1', 'EXEC', 'SETUP', 'SYSTEM', 'AI_WORKER')),
  real_time timestamptz NOT NULL DEFAULT now(),
  simulated_time timestamptz,
  audit_seq bigint,
  payload jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX event_outbox_case_seq_idx
  ON event_outbox (case_id, seq) WHERE case_id IS NOT NULL;
CREATE INDEX event_outbox_lender_seq_idx
  ON event_outbox (lender_id, seq);

CREATE FUNCTION notify_case_event() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.case_id IS NOT NULL THEN
    PERFORM pg_notify('case_events', NEW.case_id::text || ':' || NEW.seq::text);
  END IF;
  RETURN NULL;
END
$$;
CREATE TRIGGER event_outbox_notify
  AFTER INSERT ON event_outbox
  FOR EACH ROW EXECUTE FUNCTION notify_case_event();

-- Allow restricted API role to read/insert/use the outbox sequence (R15-BR4).
GRANT USAGE, SELECT ON SEQUENCE event_outbox_seq_seq TO recoveriq_app;

-- TK-11: E31 Pincode, E5 AgentProfile and E10 Allocation (Data Model and Data Dictionary; R04-BR2 – BR14, CR-03, CR-04).

-- E31 is shared reference data with no lender_id. TK-12 loads the data.gov.in directory into it; the API only reads it.
CREATE TABLE pincode (
  pincode char(6) PRIMARY KEY CHECK (pincode ~ '^[0-9]{6}$'),
  district text NOT NULL,
  state text NOT NULL,
  centroid geography(Point, 4326)  -- null when the directory has no coordinates for it (Data Model §6 Q4)
);
CREATE INDEX ON pincode USING gist (centroid);
REVOKE INSERT, UPDATE, DELETE ON pincode FROM recoveriq_app;

ALTER TABLE app_user ADD UNIQUE (id, lender_id);

CREATE TABLE agent_profile (
  user_id uuid PRIMARY KEY,
  lender_id uuid NOT NULL REFERENCES lender,
  agency_id uuid,
  iibf_cert_no text,
  iibf_valid_until date,
  engaged_before_effective_date boolean NOT NULL,  -- engaged before 2027-01-01: the CR-04 grace period
  capacity int NOT NULL DEFAULT 25 CHECK (capacity >= 0),  -- R04-BR5
  home_pincode char(6) NOT NULL CHECK (home_pincode ~ '^[0-9]{6}$'),  -- no FK until TK-12 loads E31
  skills text[] NOT NULL CHECK (skills <@ ARRAY['STANDARD', 'SMA_0', 'SMA_1', 'SMA_2', 'NPA']),
  id_card_no text NOT NULL,
  auth_letter_ref text NOT NULL,
  authorised_from date NOT NULL,
  authorised_until date NOT NULL,
  photo_ref text NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK (authorised_from <= authorised_until),
  FOREIGN KEY (user_id, lender_id) REFERENCES app_user (id, lender_id),
  FOREIGN KEY (agency_id, lender_id) REFERENCES agency (id, lender_id)
);
CREATE TRIGGER agent_profile_updated_at BEFORE UPDATE ON agent_profile FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TABLE allocation (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  case_id uuid NOT NULL,
  agent_id uuid NOT NULL,
  run_id uuid,
  method text NOT NULL CHECK (method IN ('GREEDY', 'MANUAL')),
  state text NOT NULL CHECK (state IN ('PROPOSED', 'ACTIVE', 'DISCARDED', 'ENDED')),
  rank_score numeric CHECK (rank_score BETWEEN 0 AND 1),
  eligibility jsonb NOT NULL,
  reason text,
  created_at timestamptz NOT NULL,  -- the lender's clock, so simulated time applies (R23-AC3)
  created_by uuid NOT NULL,
  confirmed_by uuid,
  confirmed_at timestamptz,
  notice_channel text CHECK (notice_channel IN ('SMS', 'EMAIL', 'POST')),
  notice_attempt_id uuid,
  notice_sent_at timestamptz,
  posted_on date,
  visitable_from timestamptz,  -- no contact before it (CR-03); null for a letter until it is posted
  ended_at timestamptz,
  end_reason text CHECK (end_reason IN ('REASSIGNED', 'PAID', 'CLOSED', 'AGENT_DEACTIVATED', 'CERT_ENDED', 'CAPACITY_LOWERED')),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK (method <> 'GREEDY' OR rank_score IS NOT NULL),
  CHECK (method <> 'MANUAL' OR reason IS NOT NULL),
  CHECK (state NOT IN ('ACTIVE', 'ENDED') OR (confirmed_by IS NOT NULL AND confirmed_at IS NOT NULL AND notice_channel IS NOT NULL)),
  CHECK ((state = 'ENDED') = (ended_at IS NOT NULL AND end_reason IS NOT NULL)),
  FOREIGN KEY (case_id, lender_id) REFERENCES collection_case (id, lender_id),
  FOREIGN KEY (agent_id, lender_id) REFERENCES app_user (id, lender_id),
  FOREIGN KEY (notice_attempt_id) REFERENCES contact_attempt (id)
);
CREATE UNIQUE INDEX allocation_one_active_idx ON allocation (case_id) WHERE state = 'ACTIVE';  -- R4 §4
CREATE INDEX ON allocation (agent_id) WHERE state = 'ACTIVE';  -- capacity and worklist (Data Model §4)
CREATE INDEX ON allocation (case_id, state);
CREATE TRIGGER allocation_updated_at BEFORE UPDATE ON allocation FOR EACH ROW EXECUTE FUNCTION set_updated_at();

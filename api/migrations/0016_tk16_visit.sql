-- TK-16: E12 Visit (Data Model §3; R06-BR1 to R06-BR9, R15-BR5).
-- Append-only visit check-ins except the L2 review fields. Each foreign key includes lender_id (R22-BR3).
CREATE TABLE visit (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),  -- client UUID from M04 (R06-BR8, R07-BR5)
  lender_id uuid NOT NULL REFERENCES lender,
  case_id uuid NOT NULL,
  agent_id uuid NOT NULL,
  lat numeric,
  lng numeric,
  geog geography(Point, 4326),
  accuracy_m numeric CHECK (accuracy_m IS NULL OR accuracy_m >= 0),
  accuracy_band text NOT NULL CHECK (accuracy_band IN ('GOOD', 'WEAK', 'POOR', 'NONE')),
  fix_source text NOT NULL CHECK (fix_source IN ('FRESH', 'LAST_KNOWN', 'NONE')),
  mocked boolean NOT NULL,
  gps_time timestamptz,
  device_time timestamptz NOT NULL,
  uptime_ms bigint NOT NULL CHECK (uptime_ms >= 0),
  received_at timestamptz NOT NULL DEFAULT now(),
  distance_m int CHECK (distance_m IS NULL OR distance_m >= 0),
  flags text[] NOT NULL DEFAULT '{}' CHECK (flags <@ ARRAY['FAR', 'MOCK_LOCATION', 'CLOCK_MISMATCH', 'NO_FIX']),
  sync_result text NOT NULL CHECK (sync_result IN ('APPLIED', 'FLAGGED_VIOLATION')),
  rule_ids text[] NOT NULL DEFAULT '{}',
  review_state text NOT NULL CHECK (review_state IN ('NOT_FLAGGED', 'FLAGGED', 'ACCEPTED', 'QUERIED')),
  reviewed_by uuid REFERENCES app_user,
  reviewed_at timestamptz,
  review_note text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  CHECK ((fix_source = 'NONE') = (lat IS NULL AND lng IS NULL AND geog IS NULL AND accuracy_m IS NULL AND gps_time IS NULL)),
  CHECK ((fix_source = 'NONE') = (accuracy_band = 'NONE')),
  CHECK (
    review_state IN ('NOT_FLAGGED', 'FLAGGED')
    OR (reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL AND review_note IS NOT NULL AND review_note <> '')
  ),
  UNIQUE (id, lender_id),
  FOREIGN KEY (case_id, lender_id) REFERENCES collection_case (id, lender_id),
  FOREIGN KEY (agent_id, lender_id) REFERENCES app_user (id, lender_id)
);

CREATE INDEX visit_geog_idx ON visit USING gist (geog);
CREATE INDEX visit_review_queue_idx ON visit (lender_id, review_state, received_at DESC, id DESC) WHERE deleted_at IS NULL;
CREATE INDEX visit_case_idx ON visit (case_id, received_at DESC) WHERE deleted_at IS NULL;
CREATE TRIGGER visit_updated_at BEFORE UPDATE ON visit FOR EACH ROW EXECUTE FUNCTION set_updated_at();

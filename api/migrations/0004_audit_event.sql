-- E22 AuditEvent: one hash chain per lender (R15-BR1 to R15-BR4). The hashes are made in app/audit.py.
CREATE TABLE audit_event (
  lender_id uuid NOT NULL REFERENCES lender,
  seq bigint NOT NULL CHECK (seq > 0),
  real_time timestamptz NOT NULL,
  device_time timestamptz,
  gps_time timestamptz,
  simulated_time timestamptz,
  actor_id uuid NOT NULL,  -- no foreign key: SYSTEM and AI_WORKER actors are not users
  actor_role text NOT NULL CHECK (actor_role IN ('AGENT', 'L2', 'L1', 'EXEC', 'SETUP', 'SYSTEM', 'AI_WORKER')),
  device_id uuid,
  action text NOT NULL,
  entity text NOT NULL,
  entity_id uuid NOT NULL,
  result text NOT NULL CHECK (result IN ('OK', 'BLOCKED', 'FLAGGED', 'REJECTED')),
  rule_ids text[],
  reason text,
  payload jsonb NOT NULL,  -- IDs and masked values only (R15-BR2)
  -- The scope of the event, so that each reader sees only their part (R17-BR4; Decision Log 2026-12-09).
  -- Both empty: a lender-wide event.
  branch_id uuid REFERENCES org_unit,
  region_id uuid REFERENCES org_unit,
  payload_hash bytea NOT NULL CHECK (length(payload_hash) = 32),
  prev_hash bytea NOT NULL CHECK (length(prev_hash) = 32),
  hash bytea NOT NULL CHECK (length(hash) = 32),
  PRIMARY KEY (lender_id, seq)
);
CREATE INDEX ON audit_event (lender_id, entity, entity_id);
CREATE INDEX ON audit_event (lender_id, actor_id);
CREATE INDEX ON audit_event (lender_id, real_time);

-- Append-only: the API can add and read events. It cannot change or delete them (R15-BR4, R15-AC5).
REVOKE UPDATE, DELETE, TRUNCATE ON audit_event FROM recoveriq_app;

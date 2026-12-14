-- TK-09: E28 MessageTemplate and E11 ContactAttempt (Data Model §3; R08-BR1, BR5, BR8, CR-07, CR-11, CR-12).
-- The CHECKs below hold for every writer: GRO footer (CR-07), DLT fields, never -P (CR-11), UTILITY only (CR-12).
ALTER TABLE collection_case ADD UNIQUE (id, lender_id);

CREATE TABLE message_template (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  key text NOT NULL CHECK (key IN ('OVERDUE_NOTICE', 'REMINDER', 'PTP_DUE', 'PAYMENT_RECEIVED', 'AGENT_ASSIGNED')),
  channel text NOT NULL CHECK (channel IN ('SMS', 'EMAIL', 'WHATSAPP')),
  language text NOT NULL CHECK (language IN ('en', 'hi', 'mr')),
  body text NOT NULL CHECK (position('{gro_name}' IN body) > 0 AND position('{gro_phone}' IN body) > 0),
  version int NOT NULL CHECK (version > 0),
  active boolean NOT NULL DEFAULT true,
  wa_category text,
  dlt_template_id text,
  dlt_header text,
  dlt_category text CHECK (dlt_category IN ('-S', '-T')),
  created_by uuid REFERENCES app_user,
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (channel <> 'SMS' OR (dlt_template_id <> '' AND dlt_header <> '' AND dlt_category IS NOT NULL
                              AND dlt_template_id IS NOT NULL AND dlt_header IS NOT NULL)),
  CHECK (channel <> 'WHATSAPP' OR wa_category IS NOT DISTINCT FROM 'UTILITY'),
  UNIQUE (lender_id, key, channel, language, version),
  UNIQUE (id, lender_id)
);
CREATE UNIQUE INDEX message_template_active_idx ON message_template (lender_id, key, channel, language) WHERE active;

CREATE TABLE contact_attempt (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  case_id uuid NOT NULL,
  borrower_id uuid NOT NULL,
  kind text NOT NULL CHECK (kind IN ('NUDGE', 'CALL')),
  channel text NOT NULL CHECK (channel IN ('SMS', 'EMAIL', 'WHATSAPP', 'BRIDGE')),
  template_id uuid,
  template_key text,
  language text,
  requested_by uuid REFERENCES app_user,
  status text NOT NULL CHECK (status IN ('SCHEDULED', 'SENT', 'DELIVERED', 'READ', 'FAILED', 'DEFERRED',
                                         'UNKNOWN', 'BLOCKED', 'CANCELLED', 'SIMULATED', 'STARTED', 'COMPLETED')),
  guard_result text NOT NULL CHECK (guard_result IN ('ALLOW', 'BLOCK')),
  rule_ids text[],
  rendered_text text,  -- what W18 shows; empty on a BLOCKED attempt
  sent_at timestamptz,
  provider_message_id text,
  created_at timestamptz NOT NULL,  -- the lender's clock, so simulated time applies (R23-AC3)
  CHECK (guard_result = 'ALLOW' OR rule_ids IS NOT NULL),
  UNIQUE (channel, provider_message_id),
  FOREIGN KEY (case_id, lender_id) REFERENCES collection_case (id, lender_id),
  FOREIGN KEY (borrower_id, lender_id) REFERENCES borrower (id, lender_id),
  FOREIGN KEY (template_id, lender_id) REFERENCES message_template (id, lender_id)
);
CREATE INDEX ON contact_attempt (borrower_id, sent_at);  -- per-borrower caps (R15-BR5)
CREATE INDEX ON contact_attempt (lender_id, created_at DESC, id DESC) WHERE status = 'SIMULATED';

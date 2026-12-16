-- TK-18: E15 PaymentLink, E17 InboundWebhookEvent and E18 Receipt (Data Model §3; R09-BR2, BR4, BR5, R10-BR1 to BR4).

CREATE TABLE payment_link (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  case_id uuid NOT NULL,
  reference_id text NOT NULL UNIQUE CHECK (length(reference_id) <= 40),  -- the Razorpay limit (R09-BR2)
  attempt_no int NOT NULL CHECK (attempt_no > 0),
  gateway_link_id text NOT NULL UNIQUE,
  amount bigint NOT NULL CHECK (amount >= 100),  -- at least ₹1
  short_url text NOT NULL,
  purpose text NOT NULL CHECK (purpose IN ('QR', 'NUDGE', 'MANAGER')),
  status text NOT NULL DEFAULT 'CREATED' CHECK (status IN ('CREATED', 'PAID', 'CANCELLED', 'EXPIRED')),
  -- Real time, never simulated time: the gateway knows only real time.
  expire_by timestamptz NOT NULL,
  poll_until timestamptz NOT NULL,
  created_by uuid REFERENCES app_user,  -- empty for a nudge link
  credited_agent_id uuid REFERENCES app_user,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (id, lender_id),
  UNIQUE (case_id, attempt_no),
  FOREIGN KEY (case_id, lender_id) REFERENCES collection_case (id, lender_id)
);
CREATE UNIQUE INDEX payment_link_one_active_idx ON payment_link (case_id) WHERE status = 'CREATED';  -- R09-AC1
CREATE INDEX payment_link_poll_idx ON payment_link (status, poll_until);
CREATE TRIGGER payment_link_updated_at
  BEFORE UPDATE ON payment_link FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE payment
  ADD FOREIGN KEY (payment_link_id, lender_id) REFERENCES payment_link (id, lender_id);

-- E17: one row for each provider event. The UNIQUE key makes a repeated event a no-op (R10-BR3).
CREATE TABLE inbound_webhook_event (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  provider text NOT NULL CHECK (provider IN ('RAZORPAY', 'SMS_GATEWAY', 'BREVO', 'WHATSAPP')),
  dedupe_key text NOT NULL,
  event_type text NOT NULL,
  state text NOT NULL CHECK (state IN ('RECEIVED', 'PROCESSED', 'UNMATCHED')),
  lender_id uuid REFERENCES lender,  -- empty until we know the case
  case_id uuid,
  gateway_link_id text,
  gateway_payment_id text,
  payload jsonb NOT NULL,  -- only the fields that we use: no personal data
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (provider, dedupe_key),
  FOREIGN KEY (case_id, lender_id) REFERENCES collection_case (id, lender_id)
);
CREATE INDEX inbound_webhook_event_unmatched_idx
  ON inbound_webhook_event (gateway_link_id) WHERE state = 'UNMATCHED';
CREATE TRIGGER inbound_webhook_event_updated_at
  BEFORE UPDATE ON inbound_webhook_event FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- The last receipt number of each lender (R09-BR4). The row lock keeps the numbers unique and without gaps.
CREATE TABLE receipt_counter (
  lender_id uuid PRIMARY KEY REFERENCES lender,
  last_number bigint NOT NULL CHECK (last_number > 0)
);

-- E18: the content is frozen when the receipt is issued.
ALTER TABLE payment ADD UNIQUE (id, lender_id);
CREATE TABLE receipt (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  payment_id uuid NOT NULL,
  number text NOT NULL,
  kind text NOT NULL CHECK (kind IN ('PROVISIONAL', 'FINAL')),
  language text NOT NULL CHECK (language IN ('en', 'hi', 'mr')),
  content jsonb NOT NULL,
  public_token text NOT NULL UNIQUE,
  sent_via text[],
  sent_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (lender_id, number),
  UNIQUE (payment_id, kind),
  FOREIGN KEY (payment_id, lender_id) REFERENCES payment (id, lender_id)
);
CREATE TRIGGER receipt_updated_at
  BEFORE UPDATE ON receipt FOR EACH ROW EXECUTE FUNCTION set_updated_at();

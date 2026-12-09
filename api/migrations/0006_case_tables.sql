-- E2 Portfolio, E6 Borrower, E7 LoanAccount, E8 Case (Data Model §3; Decision Log 2026-12-09).
-- TK-03 makes all their columns. Later tickets add the behaviour: import (TK-05), case states (TK-06),
-- score and queue (TK-07).
-- Personal fields are AES-256-GCM ciphertext with a key ID; phone and loan account number also have a
-- blind index (R16-BR3; the code is app/crypto.py).
-- A column that points to a table of a later ticket (E9, E24, E29) has no foreign key yet. That ticket
-- adds it.
-- Each foreign key between tenant rows includes lender_id, so a row cannot point to a row of another
-- lender (R22-BR3).

-- Tables that the phone pulls have updated_at (set by this trigger) and deleted_at (Data Model §1).
CREATE FUNCTION set_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at := now();
  RETURN NEW;
END
$$;

CREATE TABLE portfolio (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  code text NOT NULL,
  name text NOT NULL,
  product text NOT NULL CHECK (product IN ('PL', 'TW', 'MFI', 'CC', 'OTHER')),
  UNIQUE (lender_id, code),
  UNIQUE (id, lender_id)
);

CREATE TABLE borrower (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  name text NOT NULL,
  phone_enc bytea,
  phone_key_id text,
  phone_bidx bytea,
  email_enc bytea,
  email_key_id text,
  address_enc bytea,
  address_key_id text,
  pincode char(6) NOT NULL CHECK (pincode ~ '^[0-9]{6}$'),
  city text,
  state text NOT NULL,
  preferred_language text NOT NULL CHECK (preferred_language IN ('en', 'hi', 'mr')),
  whatsapp_opt_in_at timestamptz,
  sms_opt_out_at timestamptz,
  email_opt_out_at timestamptz,
  whatsapp_opt_out_at timestamptz,
  sentiment_score numeric CHECK (sentiment_score BETWEEN -1 AND 1),
  sentiment_band text CHECK (sentiment_band IN ('NEGATIVE', 'NEUTRAL', 'POSITIVE')),
  sentiment_at timestamptz,
  erased_at timestamptz,  -- retention erasure (R16-BR2) empties the personal fields
  is_synthetic boolean NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  -- The phone is required until retention erases it.
  CHECK (erased_at IS NOT NULL OR (phone_enc IS NOT NULL AND phone_bidx IS NOT NULL)),
  -- Each stored value has its key ID, and each key ID has its value.
  CHECK ((phone_enc IS NULL) = (phone_key_id IS NULL)),
  CHECK ((email_enc IS NULL) = (email_key_id IS NULL)),
  CHECK ((address_enc IS NULL) = (address_key_id IS NULL)),
  UNIQUE (lender_id, phone_bidx),  -- one borrower for each phone in each lender (R1-BR2)
  UNIQUE (id, lender_id)
);
CREATE TRIGGER borrower_updated_at BEFORE UPDATE ON borrower FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TABLE loan_account (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  portfolio_id uuid NOT NULL,
  borrower_id uuid NOT NULL,
  loan_account_no_enc bytea NOT NULL,
  loan_account_no_key_id text NOT NULL,
  loan_account_no_bidx bytea NOT NULL,
  loan_account_last4 char(4) NOT NULL,  -- plain, for the masked display XXXX1234 (E7)
  emi_amount bigint NOT NULL CHECK (emi_amount > 0),  -- paise
  overdue_principal bigint NOT NULL CHECK (overdue_principal >= 0),
  overdue_interest bigint NOT NULL CHECK (overdue_interest >= 0),
  penal_charges bigint NOT NULL DEFAULT 0 CHECK (penal_charges >= 0),
  penal_reason text,
  outstanding_total bigint,
  oldest_unpaid_due_date date NOT NULL,
  missed_emis int CHECK (missed_emis >= 0),
  bounce_count int CHECK (bounce_count >= 0),
  as_of_date date NOT NULL,
  last_import_batch_id uuid NOT NULL,  -- E29 arrives with the import (TK-05), which adds the foreign key
  is_synthetic boolean NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  CHECK (oldest_unpaid_due_date <= as_of_date),
  UNIQUE (lender_id, loan_account_no_bidx),  -- the account key (R1-BR1)
  UNIQUE (id, lender_id),
  FOREIGN KEY (portfolio_id, lender_id) REFERENCES portfolio (id, lender_id),
  FOREIGN KEY (borrower_id, lender_id) REFERENCES borrower (id, lender_id)
);
CREATE TRIGGER loan_account_updated_at BEFORE UPDATE ON loan_account FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- "case" is an SQL keyword, so the table is collection_case (Decision Log 2026-12-09).
CREATE TABLE collection_case (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  loan_account_id uuid NOT NULL UNIQUE,  -- one case for each account for life (R21-BR6)
  borrower_id uuid NOT NULL,
  portfolio_id uuid NOT NULL,
  branch_id uuid REFERENCES org_unit,  -- empty: the pin code has no branch (R4-BR2)
  status text NOT NULL CHECK (status IN ('OPEN', 'IN_PROGRESS', 'PTP', 'DISPUTED', 'PAID', 'CLOSED')),
  status_before_dispute text CHECK (status_before_dispute IN ('OPEN', 'IN_PROGRESS', 'PTP')),
  close_reason text CHECK (close_reason IN ('CURED_PER_LENDER_FILE', 'SETTLED', 'WRITTEN_OFF')),
  dpd int NOT NULL CHECK (dpd >= 0),
  asset_tag text NOT NULL CHECK (asset_tag IN ('STANDARD', 'SMA_0', 'SMA_1', 'SMA_2', 'NPA')),
  default_flag boolean NOT NULL,
  default_rule_version_id uuid,  -- E24 arrives in TK-06
  track text NOT NULL CHECK (track IN ('UNROUTED', 'DIGITAL', 'FIELD')),
  track_since timestamptz NOT NULL,
  track_pinned_until timestamptz,
  track_pin_reason text CHECK (track_pin_reason IN ('HARDSHIP', 'RELATIONSHIP', 'WRONG_SCORE', 'OTHER')),
  track_pin_text text,
  track_pinned_by uuid REFERENCES app_user,
  overdue_amount bigint NOT NULL,  -- paise
  pending_amount bigint NOT NULL DEFAULT 0 CHECK (pending_amount >= 0),
  latest_score_id uuid,  -- E9 arrives in TK-07
  holdout boolean NOT NULL,
  legal_hold boolean NOT NULL DEFAULT false,
  opened_at timestamptz,
  paid_at timestamptz,
  closed_at timestamptz,
  reopened_at timestamptz,
  version int NOT NULL DEFAULT 1,
  is_synthetic boolean NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  CHECK ((close_reason IS NOT NULL) = (status = 'CLOSED')),  -- Data Model §4 Checks
  CHECK (track_pin_reason IS DISTINCT FROM 'OTHER' OR track_pin_text IS NOT NULL),
  FOREIGN KEY (loan_account_id, lender_id) REFERENCES loan_account (id, lender_id),
  FOREIGN KEY (borrower_id, lender_id) REFERENCES borrower (id, lender_id),
  FOREIGN KEY (portfolio_id, lender_id) REFERENCES portfolio (id, lender_id)
);
CREATE TRIGGER collection_case_updated_at BEFORE UPDATE ON collection_case FOR EACH ROW EXECUTE FUNCTION set_updated_at();
-- The queue index (Data Model §4). TK-07 adds the score to it.
CREATE INDEX ON collection_case (lender_id, branch_id, status) WHERE status IN ('OPEN', 'IN_PROGRESS', 'PTP', 'DISPUTED');
CREATE INDEX ON collection_case (borrower_id);
CREATE INDEX ON loan_account (borrower_id);

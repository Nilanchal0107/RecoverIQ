-- TK-22: the nudge cadence, the live channels and the opt-outs (E6, E11, E18, E41; R08-BR1 to R08-BR8).

ALTER TABLE contact_attempt
  ADD COLUMN cadence_step text CHECK (cadence_step IN ('DAY_0', 'DAY_3', 'DAY_7', 'DAY_14', 'PTP_DUE', 'EVENT')),
  ADD COLUMN cadence_since timestamptz,  -- the start of the DIGITAL track that this step counts from
  ADD COLUMN promise_id uuid,            -- the promise of a PTP_DUE step
  ADD COLUMN send_after timestamptz,     -- the send loop works on a waiting row from this time (the lender's clock)
  ADD COLUMN delivered_at timestamptz,
  ADD COLUMN read_at timestamptz,
  ADD COLUMN fallback_of_id uuid REFERENCES contact_attempt,
  ADD COLUMN updated_at timestamptz NOT NULL DEFAULT now(),
  ADD FOREIGN KEY (promise_id, lender_id) REFERENCES promise_to_pay (id, lender_id);
UPDATE contact_attempt SET updated_at = created_at;
CREATE TRIGGER contact_attempt_updated_at
  BEFORE UPDATE ON contact_attempt FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Each step goes one time. A fallback is a new row for the same step (R08-BR1), so it is not in these indexes.
CREATE UNIQUE INDEX contact_attempt_step_idx ON contact_attempt (case_id, cadence_since, cadence_step)
  WHERE cadence_since IS NOT NULL AND fallback_of_id IS NULL;
CREATE UNIQUE INDEX contact_attempt_promise_idx ON contact_attempt (promise_id)
  WHERE promise_id IS NOT NULL AND fallback_of_id IS NULL;
-- One message has at most one fallback, so a step can never go on two more channels.
CREATE UNIQUE INDEX contact_attempt_fallback_idx ON contact_attempt (fallback_of_id) WHERE fallback_of_id IS NOT NULL;
CREATE INDEX contact_attempt_waiting_idx ON contact_attempt (lender_id, send_after)
  WHERE status IN ('SCHEDULED', 'DEFERRED', 'UNKNOWN');
CREATE INDEX collection_case_digital_idx ON collection_case (lender_id, track_since) WHERE track = 'DIGITAL';

-- The message of a receipt. A live message is sent after the receipt is made, and then it fills `sent_at`.
ALTER TABLE receipt ADD COLUMN message_attempt_id uuid REFERENCES contact_attempt;
CREATE INDEX receipt_message_idx ON receipt (message_attempt_id);
CREATE INDEX allocation_notice_idx ON allocation (notice_attempt_id);

-- After a hard bounce the address is bad, and email to it stops (Integration Specs §2.4).
ALTER TABLE borrower ADD COLUMN email_bounced_at timestamptz;

-- E41: the replies of borrowers. `text` is personal data: it is never in a log, an event or the audit chain.
CREATE TABLE inbound_message (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  borrower_id uuid NOT NULL,
  channel text NOT NULL CHECK (channel IN ('SMS', 'WHATSAPP', 'EMAIL')),
  text text,
  is_opt_out boolean NOT NULL,
  received_at timestamptz NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (borrower_id, lender_id) REFERENCES borrower (id, lender_id)
);
CREATE INDEX ON inbound_message (borrower_id, received_at DESC);
CREATE TRIGGER inbound_message_updated_at
  BEFORE UPDATE ON inbound_message FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- TK-17: E35 MfiMeeting, E27 Recording, and E11 ContactAttempt call columns
-- (Data Model §3; R06-AC6, R15-BR6, R15-AC8, R16-BR2, CR-02, CR-14).
-- Every foreign key between tenant rows includes lender_id (R22-BR3).

ALTER TABLE contact_attempt
  ADD COLUMN call_session_id text,
  ADD COLUMN call_duration_s int CHECK (call_duration_s IS NULL OR call_duration_s >= 0),
  ADD CONSTRAINT contact_attempt_id_lender_key UNIQUE (id, lender_id);

CREATE UNIQUE INDEX contact_attempt_call_session_idx
  ON contact_attempt (call_session_id)
  WHERE call_session_id IS NOT NULL;

-- E35 MfiMeeting: microfinance meeting attendance captured on M11 / synced via MFI_MEETING.
CREATE TABLE mfi_meeting (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  case_id uuid NOT NULL,
  borrower_id uuid NOT NULL,
  agent_id uuid NOT NULL,
  meeting_date date NOT NULL,
  attended boolean NOT NULL,
  device_time timestamptz,
  gps_time timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  UNIQUE (id, lender_id),
  UNIQUE (borrower_id, meeting_date),
  FOREIGN KEY (case_id, lender_id) REFERENCES collection_case (id, lender_id),
  FOREIGN KEY (borrower_id, lender_id) REFERENCES borrower (id, lender_id),
  FOREIGN KEY (agent_id, lender_id) REFERENCES app_user (id, lender_id)
);
CREATE INDEX mfi_meeting_borrower_date_idx
  ON mfi_meeting (borrower_id, meeting_date DESC, created_at DESC)
  WHERE deleted_at IS NULL;
CREATE INDEX mfi_meeting_case_idx
  ON mfi_meeting (case_id)
  WHERE deleted_at IS NULL;
CREATE INDEX mfi_meeting_lender_updated_idx
  ON mfi_meeting (lender_id, updated_at);
CREATE TRIGGER mfi_meeting_updated_at
  BEFORE UPDATE ON mfi_meeting FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- E27 Recording: one row per bridged call (CR-02, R15-AC8, R16-BR2).
CREATE TABLE recording (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  contact_attempt_id uuid NOT NULL UNIQUE,
  storage_ref text NOT NULL,
  sha256 text NOT NULL,
  notice_played_at timestamptz NOT NULL,
  retain_until timestamptz NOT NULL,
  state text NOT NULL CHECK (state IN ('KEPT', 'HELD', 'PURGED')),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  UNIQUE (id, lender_id),
  FOREIGN KEY (contact_attempt_id, lender_id) REFERENCES contact_attempt (id, lender_id)
);
CREATE INDEX recording_state_retain_idx ON recording (state, retain_until);
CREATE TRIGGER recording_updated_at
  BEFORE UPDATE ON recording FOR EACH ROW EXECUTE FUNCTION set_updated_at();

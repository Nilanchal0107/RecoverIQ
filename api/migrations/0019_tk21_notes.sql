-- TK-21: E13 Note, E38 TranscriptVersion, and the AI worker job table (Data Model §3; Architecture AD-13, AD-14;
-- R20-BR1 to R20-BR8, R07-BR8). Every foreign key between tenant rows includes lender_id (R22-BR3).

-- E13 Note: a typed note or a voice note, created on the phone with its client UUID (R07-BR5).
CREATE TABLE note (
  id uuid PRIMARY KEY,
  lender_id uuid NOT NULL REFERENCES lender,
  case_id uuid NOT NULL,
  agent_id uuid NOT NULL,
  kind text NOT NULL CHECK (kind IN ('TEXT', 'VOICE')),
  language text NOT NULL,
  text text,
  consent_given boolean,
  audio_ref text,  -- file path under FILE_STORE_DIR (AD-14); set when the upload is confirmed
  audio_sha256 text UNIQUE,  -- the upload key (R07-BR8)
  audio_bytes int CHECK (audio_bytes > 0 AND audio_bytes <= 2097152),  -- R20-BR3: under 2 MB
  duration_s int CHECK (duration_s > 0 AND duration_s <= 120),  -- R20-BR3: 2 minutes
  state text NOT NULL CHECK (state IN ('SYNCED', 'CAPTURED', 'UPLOADED', 'TRANSCRIBING', 'TRANSCRIBED', 'FAILED')),
  transcribe_attempts smallint NOT NULL DEFAULT 0,
  captured_at timestamptz NOT NULL,
  gps_time timestamptz,
  uploaded_at timestamptz,
  retain_until timestamptz,
  purged_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  UNIQUE (id, lender_id),
  FOREIGN KEY (case_id, lender_id) REFERENCES collection_case (id, lender_id),
  FOREIGN KEY (agent_id, lender_id) REFERENCES app_user (id, lender_id),
  CHECK (kind = 'VOICE' OR (text IS NOT NULL AND state = 'SYNCED')),
  -- R20-BR4: a voice note exists only with the borrower's consent.
  CHECK (kind = 'TEXT' OR (consent_given AND language IN ('en', 'hi', 'mr') AND audio_sha256 IS NOT NULL
                           AND audio_bytes IS NOT NULL AND duration_s IS NOT NULL AND state <> 'SYNCED'
                           AND retain_until IS NOT NULL))
);
CREATE INDEX note_case_idx ON note (case_id);
CREATE INDEX note_retain_idx ON note (retain_until);
CREATE TRIGGER note_updated_at BEFORE UPDATE ON note FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- E38 TranscriptVersion: version 1 is the machine transcript; each agent correction adds one (R20-BR7).
CREATE TABLE transcript_version (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  note_id uuid NOT NULL,
  version int NOT NULL CHECK (version >= 1),
  text text NOT NULL,
  source text NOT NULL CHECK (source IN ('AI', 'AGENT')),
  model_name text,
  model_version text,
  edited_by uuid,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (note_id, version),
  FOREIGN KEY (note_id, lender_id) REFERENCES note (id, lender_id),
  FOREIGN KEY (edited_by, lender_id) REFERENCES app_user (id, lender_id),
  CHECK ((source = 'AI' AND model_version IS NOT NULL AND version = 1) OR (source = 'AGENT' AND edited_by IS NOT NULL))
);

-- AD-13: jobs the AI worker pulls over HTTPS. A row survives restarts; an expired lease is claimed again.
CREATE TABLE worker_job (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  kind text NOT NULL CHECK (kind IN ('SCORE_V2', 'TRANSCRIBE', 'SENTIMENT_BATCH', 'LEARNING_LABELS', 'LEARNING_PROPOSAL')),
  entity_id uuid NOT NULL,
  input jsonb NOT NULL,  -- pseudonymised: IDs and features only (R16-BR1)
  state text NOT NULL CHECK (state IN ('QUEUED', 'RUNNING', 'DONE', 'FAILED')),
  attempts smallint NOT NULL DEFAULT 0,
  max_attempts smallint NOT NULL,
  lease_until timestamptz,
  last_error text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (kind, entity_id)
);
CREATE INDEX worker_job_claim_idx ON worker_job (kind, state, created_at);
CREATE TRIGGER worker_job_updated_at BEFORE UPDATE ON worker_job FOR EACH ROW EXECUTE FUNCTION set_updated_at();

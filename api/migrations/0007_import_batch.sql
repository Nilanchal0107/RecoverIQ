-- TK-05: E29 ImportBatch (Data Model; R01-BR5, R01-BR8, R01-BR9)
CREATE TABLE import_batch (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  uploaded_by uuid NOT NULL REFERENCES app_user,
  source text NOT NULL CHECK (source IN ('FILE', 'SEED')),
  file_name text NOT NULL,
  file_sha256 text NOT NULL,
  format text NOT NULL CHECK (format IN ('CSV', 'JSON')),
  as_of_date date NOT NULL,
  state text NOT NULL CHECK (state IN ('UPLOADED', 'VALIDATING', 'COMPLETED', 'FAILED')),
  created_count int NOT NULL DEFAULT 0,
  updated_count int NOT NULL DEFAULT 0,
  unchanged_count int NOT NULL DEFAULT 0,
  closed_count int NOT NULL DEFAULT 0,
  rejected jsonb NOT NULL DEFAULT '[]'::jsonb,
  is_synthetic boolean NOT NULL CHECK (is_synthetic),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TRIGGER import_batch_updated_at
  BEFORE UPDATE ON import_batch FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE INDEX import_batch_lender_created
  ON import_batch (lender_id, created_at DESC);

ALTER TABLE loan_account
  ADD CONSTRAINT loan_account_last_import_batch_fk
  FOREIGN KEY (last_import_batch_id) REFERENCES import_batch(id);

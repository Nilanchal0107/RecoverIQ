-- TK-24: E39 OutcomeLabel, and the scorecard inputs of each score row (Data Model §3; R14-BR1, R14-BR2).

-- The inputs the v1 scorecard read when the row was written, and the case track at that moment, so the learning job
-- can measure each input's bad rate and refit its points (R14-BR2). Empty on rows written before TK-24.
ALTER TABLE score ADD COLUMN inputs jsonb;
CREATE INDEX score_lender_computed_idx ON score (lender_id, computed_at);

-- E39: each score row is labelled 30 days after it was written (R14-BR1).
CREATE TABLE outcome_label (
  score_id uuid PRIMARY KEY,
  lender_id uuid NOT NULL REFERENCES lender,
  label text NOT NULL CHECK (label IN ('GOOD', 'BAD', 'EXCLUDED')),
  labelled_at timestamptz NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (score_id, lender_id) REFERENCES score (id, lender_id)
);
CREATE INDEX outcome_label_lender_idx ON outcome_label (lender_id, labelled_at);

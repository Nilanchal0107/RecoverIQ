-- TK-25: E37 SentimentSignal (Data Model §3; R19-BR1, R19-BR6). The person score lives on E6 (R19-BR2).
-- E26 SentimentAggregate is not stored: the roll-up and the 30-day comparison are computed from E37 for the
-- caller's own scope (R19-BR3 – BR5), so a snapshot per scope is not needed.
CREATE TABLE sentiment_signal (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  borrower_id uuid NOT NULL,
  case_id uuid NOT NULL,
  source_kind text NOT NULL CHECK (source_kind IN ('NOTE', 'REPLY', 'OUTCOME', 'PROMISE')),
  source_id uuid NOT NULL,
  value smallint NOT NULL CHECK (value IN (-1, 0, 1)),
  confidence numeric CHECK (confidence BETWEEN 0 AND 1),  -- a model label only; below 0.6 counts as 0 (R19-BR1)
  label_by text NOT NULL CHECK (label_by IN ('AI', 'RULES')),
  model_version text NOT NULL,
  reason text NOT NULL CHECK (char_length(reason) <= 80),  -- masked excerpt or an outcome code; free text (R16-BR2)
  occurred_at timestamptz NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (source_kind, source_id),
  CHECK (label_by = 'RULES' OR confidence IS NOT NULL),
  FOREIGN KEY (borrower_id, lender_id) REFERENCES borrower (id, lender_id),
  FOREIGN KEY (case_id, lender_id) REFERENCES collection_case (id, lender_id)
);
CREATE INDEX sentiment_signal_person_idx ON sentiment_signal (borrower_id, occurred_at);
CREATE INDEX sentiment_signal_lender_idx ON sentiment_signal (lender_id, occurred_at);

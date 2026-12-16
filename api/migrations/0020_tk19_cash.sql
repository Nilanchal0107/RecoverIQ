-- TK-19: cash (E16, E28; R09-BR3 to R09-BR5, R10-BR5, R21-BR5).

-- The part of a confirmed payment that the borrower did not owe. The L2 manager refunds it in the lender's books.
ALTER TABLE payment ADD COLUMN excess_amount bigint NOT NULL DEFAULT 0
  CHECK (excess_amount >= 0 AND excess_amount <= amount);
CREATE INDEX payment_excess_idx ON payment (lender_id, case_id) WHERE excess_amount > 0;
-- The cash of one borrower in one day (CR-19).
CREATE INDEX payment_borrower_cash_idx ON payment (borrower_id, collected_at) WHERE source = 'CASH';
ALTER TABLE payment ADD CHECK (source <> 'CASH' OR state <> 'CONFIRMED' OR bank_ref IS NOT NULL);

-- The message for a PROVISIONAL cash receipt has its own approved text (R08-BR5; Decision Log 2026-12-16).
ALTER TABLE message_template DROP CONSTRAINT message_template_key_check;
ALTER TABLE message_template ADD CONSTRAINT message_template_key_check CHECK (
  key IN ('OVERDUE_NOTICE', 'REMINDER', 'PTP_DUE', 'PAYMENT_RECEIVED', 'CASH_RECEIVED', 'AGENT_ASSIGNED'));

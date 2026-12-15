-- TK-14: offline sync (Offline Sync Spec; R07-BR4 to R07-BR7, R17-BR6).
-- E23 SyncChange, E34 AgentTask, and the E32 last-contact fields that drive the L2 warning on revoke.

ALTER TABLE agent_device
  ADD COLUMN last_contact_at timestamptz,
  ADD COLUMN unsent_rows_at_last_contact int CHECK (unsent_rows_at_last_contact >= 0);

-- E23: one row per applied or rejected push row. DUPLICATE is answered, never stored. No payload, so no
-- personal data; kept as long as its case (Data Model §6 Q2).
CREATE TABLE sync_change (
  idempotency_key uuid PRIMARY KEY,  -- the client UUID (R07-BR5)
  lender_id uuid NOT NULL REFERENCES lender,
  device_id uuid NOT NULL REFERENCES agent_device,
  user_id uuid NOT NULL REFERENCES app_user,
  action_type text NOT NULL CHECK (action_type IN (
    'VISIT_CHECKIN', 'OUTCOME', 'PROMISE', 'DISPUTE', 'CASH', 'NOTE_TEXT', 'NOTE_VOICE', 'MFI_MEETING', 'CALL_REMINDER'
  )),
  case_id uuid,
  entity_id uuid,
  result text NOT NULL CHECK (result IN ('APPLIED', 'FLAGGED_VIOLATION', 'REJECTED_REASSIGNED', 'REJECTED_INVALID')),
  reason text,
  received_at timestamptz NOT NULL DEFAULT now(),
  CHECK (result NOT LIKE 'REJECTED%' OR reason IS NOT NULL)
);
CREATE INDEX ON sync_change (case_id);

-- E34 AgentTask (R11-BR5, R07-BR1). TK-14 writes CALL_REMINDER; the breach job (TK-20) writes follow-ups.
CREATE TABLE agent_task (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),  -- the client UUID for a phone reminder
  lender_id uuid NOT NULL REFERENCES lender,
  case_id uuid NOT NULL,
  agent_id uuid NOT NULL,
  kind text NOT NULL CHECK (kind IN ('FOLLOW_UP_CALL', 'FOLLOW_UP_REST', 'CALL_REMINDER')),
  promise_id uuid,
  due_at timestamptz NOT NULL,
  state text NOT NULL CHECK (state IN ('OPEN', 'DONE', 'ESCALATED')),
  done_by_outcome_id uuid REFERENCES contact_outcome,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  CHECK (kind = 'CALL_REMINDER' OR promise_id IS NOT NULL),
  FOREIGN KEY (case_id, lender_id) REFERENCES collection_case (id, lender_id),
  FOREIGN KEY (agent_id, lender_id) REFERENCES app_user (id, lender_id),
  FOREIGN KEY (promise_id, lender_id) REFERENCES promise_to_pay (id, lender_id)
);
CREATE INDEX ON agent_task (case_id, state);
CREATE TRIGGER agent_task_updated_at BEFORE UPDATE ON agent_task FOR EACH ROW EXECUTE FUNCTION set_updated_at();

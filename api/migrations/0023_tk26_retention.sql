-- TK-26: the retention purge (R16-BR2, R15-BR4; Data Model §5).

-- E7: the purge empties the loan account number. `erased_at` tells that the case of this account is erased.
ALTER TABLE loan_account
  ALTER COLUMN loan_account_no_enc DROP NOT NULL,
  ALTER COLUMN loan_account_no_key_id DROP NOT NULL,
  ALTER COLUMN loan_account_no_bidx DROP NOT NULL,
  ADD COLUMN erased_at timestamptz,
  ADD CONSTRAINT loan_account_number_check CHECK (
    erased_at IS NOT NULL OR (loan_account_no_enc IS NOT NULL AND loan_account_no_bidx IS NOT NULL)),
  ADD CONSTRAINT loan_account_key_check CHECK ((loan_account_no_enc IS NULL) = (loan_account_no_key_id IS NULL));

-- The events of one case: the purge and the evidence pack read them (R15-BR8).
CREATE INDEX audit_event_case_idx ON audit_event (lender_id, (payload->>'case_id'));

-- The API user cannot change audit rows (R15-BR4). This function is the one exception. It runs with the rights of the
-- table owner, and it can only put tombstones on the events of one case. It checks the rules again: the case is paid or
-- closed for 1 year or more, it has no legal hold, and the purge erased its loan number before this call.
-- It does not touch the three hash fields. It returns the changed events.
CREATE FUNCTION tombstone_case_audit(p_case uuid) RETURNS SETOF audit_event
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, public, pg_temp AS $$
DECLARE
  v_lender uuid;
BEGIN
  SELECT c.lender_id INTO v_lender
  FROM public.collection_case c
  JOIN public.loan_account a ON a.id = c.loan_account_id
  JOIN public.lender l ON l.id = c.lender_id
  WHERE c.id = p_case AND a.erased_at IS NOT NULL AND NOT c.legal_hold
    AND CASE c.status WHEN 'PAID' THEN c.paid_at WHEN 'CLOSED' THEN c.closed_at END + interval '12 months'
        < now() + CASE WHEN l.demo_mode THEN coalesce(l.simulated_offset, interval '0') ELSE interval '0' END;
  IF v_lender IS NULL THEN
    RAISE EXCEPTION 'The audit events of this case cannot be erased (R16-BR2)';
  END IF;
  RETURN QUERY
    UPDATE public.audit_event e
    SET payload = jsonb_build_object('tombstone', true, 'case_id', p_case, 'rule', 'R16-BR2'),
        reason = CASE WHEN e.reason IS NOT NULL THEN '[erased]' END
    WHERE e.lender_id = v_lender
      AND (e.payload->>'case_id' = p_case::text OR (e.entity = 'collection_case' AND e.entity_id = p_case))
      AND e.action <> 'RETENTION_PURGED'  -- these events prove the other tombstones
    RETURNING e.*;
END
$$;
REVOKE ALL ON FUNCTION tombstone_case_audit(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION tombstone_case_audit(uuid) TO recoveriq_app;

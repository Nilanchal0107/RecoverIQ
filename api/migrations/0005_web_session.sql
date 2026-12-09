-- E43 WebSession: one row for each web sign-in (R17-BR6; Decision Log 2026-12-09).
-- The refresh token is random. The table keeps only its SHA-256 hash (API Contracts §1).
CREATE TABLE web_session (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES app_user,
  refresh_token_hash text NOT NULL UNIQUE,
  created_at timestamptz NOT NULL DEFAULT now(),
  expires_at timestamptz NOT NULL,  -- 12 hours after sign-in; a refresh does not make it longer
  revoked_at timestamptz,
  revoke_reason text CHECK (revoke_reason IN ('LOGOUT', 'DEACTIVATED')),
  CHECK ((revoked_at IS NULL) = (revoke_reason IS NULL))
);
CREATE INDEX ON web_session (user_id) WHERE revoked_at IS NULL;

-- Sign-in ignores the case of the email address. Thus two accounts cannot differ only in case.
CREATE UNIQUE INDEX app_user_email_lower ON app_user (lower(email));

-- E1 Lender, E3 OrgUnit, E4 User, E40 LenderSetting (Data Model and Data Dictionary); R17-BR1, BR3.
CREATE TABLE lender (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  type text NOT NULL CHECK (type IN ('BANK', 'NBFC', 'COOP')),
  gro_name text NOT NULL,
  gro_phone text NOT NULL,
  gro_email text NOT NULL,
  gro_address text NOT NULL,
  default_language text NOT NULL DEFAULT 'en' CHECK (default_language IN ('en', 'hi', 'mr')),
  demo_mode boolean NOT NULL DEFAULT false,
  simulated_offset interval,
  is_synthetic boolean NOT NULL,
  CHECK (simulated_offset IS NULL OR demo_mode)
);

CREATE TABLE org_unit (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  kind text NOT NULL CHECK (kind IN ('REGION', 'BRANCH')),
  parent_id uuid REFERENCES org_unit,
  name text NOT NULL,
  state text,
  city text,
  CHECK ((kind = 'BRANCH') = (parent_id IS NOT NULL))
);
CREATE INDEX ON org_unit (lender_id);
CREATE INDEX ON org_unit (parent_id);

CREATE TABLE app_user (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid REFERENCES lender,
  role text NOT NULL CHECK (role IN ('AGENT', 'L2', 'L1', 'EXEC', 'SETUP')),
  org_unit_id uuid REFERENCES org_unit,
  name text NOT NULL,
  email text UNIQUE,
  phone text,
  password_hash text,
  state text NOT NULL DEFAULT 'ACTIVE' CHECK (state IN ('ACTIVE', 'DEACTIVATED')),
  created_by uuid REFERENCES app_user,
  -- EXEC and SETUP have no org unit; every other role has one (E4).
  CHECK ((role IN ('EXEC', 'SETUP')) = (org_unit_id IS NULL)),
  CHECK (role = 'SETUP' OR lender_id IS NOT NULL)
);

CREATE TABLE lender_setting (
  lender_id uuid NOT NULL REFERENCES lender,
  key text NOT NULL,
  version int NOT NULL,
  value jsonb NOT NULL,
  active boolean NOT NULL DEFAULT true,
  created_by uuid REFERENCES app_user,
  PRIMARY KEY (lender_id, key, version)
);
CREATE UNIQUE INDEX ON lender_setting (lender_id, key) WHERE active;

-- TK-10: E30 BranchPincode and E36 Agency (Data Model and Data Dictionary; R04-BR2, CR-13, R15-BR10).
-- E30.pincode has no foreign key to E31 yet: the pin-code directory (T-03) and its table arrive with the seed (TK-12).
-- Each foreign key between tenant rows includes lender_id, so a row cannot point to another lender (R22-BR3).
ALTER TABLE org_unit ADD UNIQUE (id, lender_id);

CREATE TABLE branch_pincode (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  branch_id uuid NOT NULL,
  pincode char(6) NOT NULL CHECK (pincode ~ '^[0-9]{6}$'),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (lender_id, pincode),  -- one branch for each pin code (E30)
  FOREIGN KEY (branch_id, lender_id) REFERENCES org_unit (id, lender_id)
);
CREATE INDEX ON branch_pincode (branch_id);
CREATE TRIGGER branch_pincode_updated_at BEFORE UPDATE ON branch_pincode FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TABLE agency (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  name text NOT NULL CHECK (name <> ''),
  type text NOT NULL CHECK (type IN ('CORPORATE', 'INDIVIDUAL')),
  correspondence_address text NOT NULL CHECK (correspondence_address <> ''),
  engagement_start date NOT NULL,
  engagement_end date,
  purpose text NOT NULL CHECK (purpose <> ''),
  changed_at timestamptz NOT NULL,  -- the reminder fires when this is 7 days old (CR-13)
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK (engagement_end IS NULL OR engagement_end >= engagement_start),
  UNIQUE (id, lender_id)
);
CREATE INDEX ON agency (lender_id);
CREATE TRIGGER agency_updated_at BEFORE UPDATE ON agency FOR EACH ROW EXECUTE FUNCTION set_updated_at();

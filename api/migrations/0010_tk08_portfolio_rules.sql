-- TK-08: E21 PortfolioRule and DefaultRulePreview (Data Model §3; R03-BR2, R15-BR5, R18-BR4).
-- Every foreign key between tenant rows includes lender_id (R22-BR3).

-- E21 PortfolioRule: one active version per (portfolio_id, kind); created_by is NULL only for seeded v1 rules.
CREATE TABLE portfolio_rule (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  portfolio_id uuid NOT NULL,
  kind text NOT NULL CHECK (kind IN ('CONTACT_WINDOW', 'CONTACT_CAPS', 'MFI_MEETING_GATE', 'TRACK_THRESHOLD')),
  version int NOT NULL CHECK (version > 0),
  params jsonb NOT NULL,
  rule_ids text[] NOT NULL,
  active boolean NOT NULL DEFAULT true,
  created_by uuid REFERENCES app_user,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  UNIQUE (portfolio_id, kind, version),
  UNIQUE (id, lender_id),
  FOREIGN KEY (portfolio_id, lender_id) REFERENCES portfolio (id, lender_id)
);
CREATE UNIQUE INDEX portfolio_rule_active_idx
  ON portfolio_rule (portfolio_id, kind) WHERE active;
CREATE TRIGGER portfolio_rule_updated_at
  BEFORE UPDATE ON portfolio_rule FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Backfill v1 portfolio rules for existing portfolios (Business Rules Catalogue §6.1).
INSERT INTO portfolio_rule (lender_id, portfolio_id, kind, version, params, rule_ids, active, created_by)
SELECT p.lender_id, p.id, 'TRACK_THRESHOLD', 1, '{"threshold": 70}'::jsonb, ARRAY['R03-BR2'], true, NULL
FROM portfolio p
WHERE NOT EXISTS (
  SELECT 1 FROM portfolio_rule pr WHERE pr.portfolio_id = p.id AND pr.kind = 'TRACK_THRESHOLD'
);

INSERT INTO portfolio_rule (lender_id, portfolio_id, kind, version, params, rule_ids, active, created_by)
SELECT p.lender_id,
       p.id,
       'CONTACT_WINDOW',
       1,
       CASE WHEN p.product = 'MFI' THEN '{"start": "09:00", "end": "18:00"}'::jsonb
            ELSE '{"start": "08:00", "end": "19:00"}'::jsonb END,
       ARRAY['CR-01', 'R15-BR5'],
       true,
       NULL
FROM portfolio p
WHERE NOT EXISTS (
  SELECT 1 FROM portfolio_rule pr WHERE pr.portfolio_id = p.id AND pr.kind = 'CONTACT_WINDOW'
);

INSERT INTO portfolio_rule (lender_id, portfolio_id, kind, version, params, rule_ids, active, created_by)
SELECT p.lender_id, p.id, 'CONTACT_CAPS', 1, '{"daily": 3, "weekly": 10}'::jsonb, ARRAY['CR-06', 'R15-BR5'], true, NULL
FROM portfolio p
WHERE NOT EXISTS (
  SELECT 1 FROM portfolio_rule pr WHERE pr.portfolio_id = p.id AND pr.kind = 'CONTACT_CAPS'
);

INSERT INTO portfolio_rule (lender_id, portfolio_id, kind, version, params, rule_ids, active, created_by)
SELECT p.lender_id,
       p.id,
       'MFI_MEETING_GATE',
       1,
       jsonb_build_object('enabled', p.product = 'MFI'),
       ARRAY['R15-BR6'],
       true,
       NULL
FROM portfolio p
WHERE NOT EXISTS (
  SELECT 1 FROM portfolio_rule pr WHERE pr.portfolio_id = p.id AND pr.kind = 'MFI_MEETING_GATE'
);

-- Persisted impact preview token required by PUT /portfolios/{id}/default-rule (O73 -> O21, R18-BR4).
CREATE TABLE default_rule_preview (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lender_id uuid NOT NULL REFERENCES lender,
  portfolio_id uuid NOT NULL,
  base_rule_id uuid NOT NULL,
  params jsonb NOT NULL,
  preview jsonb NOT NULL,
  created_by uuid NOT NULL REFERENCES app_user,
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (portfolio_id, lender_id) REFERENCES portfolio (id, lender_id),
  FOREIGN KEY (base_rule_id, lender_id) REFERENCES default_rule (id, lender_id)
);
CREATE INDEX default_rule_preview_portfolio_idx
  ON default_rule_preview (portfolio_id, created_at DESC);

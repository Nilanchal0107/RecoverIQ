-- The database role of the API (R15-BR4, Permissions Matrix §4 "Database"; Decision Log 2026-12-09).
-- `recoveriq_app` is a group role that cannot log in. The API logs in as a user that is a member of
-- it (DATABASE_URL). Migrations log in as the owner of the tables (MIGRATION_DATABASE_URL).
-- A role belongs to the whole server, not to one database. Thus create it only if it is missing.
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'recoveriq_app') THEN
    CREATE ROLE recoveriq_app NOLOGIN;
  END IF;
END
$$;

-- Read and write on the tables that exist now and on the tables that later migrations make.
-- A table that needs less (for example audit_event) removes the extra rights where it is made.
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO recoveriq_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO recoveriq_app;

-- The API does not need these tables: the migration list, and the PostGIS reference table (read only).
REVOKE ALL ON schema_migration FROM recoveriq_app;
REVOKE INSERT, UPDATE, DELETE ON spatial_ref_sys FROM recoveriq_app;

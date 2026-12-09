#!/bin/sh
# Runs one time, when the database volume is new (the postgres image runs /docker-entrypoint-initdb.d).
# It makes the restricted login of the API (R15-BR4; Decision Log 2026-12-09):
# - recoveriq_app: a group role with no login. Migration 0003 gives it its rights on the tables.
# - recoveriq_api: the login of the API (DATABASE_URL). It gets the rights of recoveriq_app.
set -eu
: "${APP_DB_PASSWORD:?set APP_DB_PASSWORD in .env}"
psql -v ON_ERROR_STOP=1 -v app_password="$APP_DB_PASSWORD" --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
CREATE ROLE recoveriq_app NOLOGIN;
CREATE ROLE recoveriq_api LOGIN PASSWORD :'app_password' IN ROLE recoveriq_app;
SQL

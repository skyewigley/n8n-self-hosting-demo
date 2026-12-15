#!/bin/sh
# Runs once, when the Postgres volume is first created.
# n8n keeps its own data in the default database; the demo data lives in "monitor".
set -e

psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "create database monitor"
psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d monitor -f /docker-entrypoint-initdb.d/schema/monitor.sql

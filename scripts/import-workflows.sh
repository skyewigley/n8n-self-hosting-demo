#!/bin/sh
# Imports the local database credential and every demo workflow into n8n.
# Run from the repo root once the local stack is up:
#   sh scripts/import-workflows.sh
#
# Running it again resets the demo workflows to the versions in this repo,
# overwriting any changes made to them in the n8n editor.
set -e

docker compose -f docker-compose.local.yml exec -T n8n sh -c '
  n8n import:credentials --input=/workflows/credentials/monitor-db.local.json
  for folder in /workflows/0*/; do
    n8n import:workflow --separate --input="$folder"
  done

  # Sub-workflows have to be published before another workflow can call them.
  n8n publish:workflow --id=discoverProducts
  n8n publish:workflow --id=checkProductBtch
'

# Postgres with the init scripts baked in, so they don't depend on a bind mount
# (Coolify mounts ./database as an empty folder).
FROM postgres:18.7-alpine

COPY init.sh /docker-entrypoint-initdb.d/init.sh
COPY schema /docker-entrypoint-initdb.d/schema

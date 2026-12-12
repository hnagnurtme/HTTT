#!/usr/bin/env bash
# Tạo (idempotent) từng site trong $SITES: ERPNext + paams + pgvector + scheduler.
set -euo pipefail

SITES="${SITES:-nam-phuoc.localhost,duy-xuyen.localhost}"
DB_TYPE="${DB_TYPE:-postgres}"
DB_HOST="${DB_HOST:-db}"
DB_PORT="${DB_PORT:-5432}"
DB_PASSWORD="${DB_PASSWORD:-paams_dev_pass}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:-admin}"

cd /home/frappe/frappe-bench

IFS=',' read -ra SITE_LIST <<< "$SITES"
for SITE_NAME in "${SITE_LIST[@]}"; do
  if [ -d "sites/${SITE_NAME}" ]; then
    echo "[init-site] Site '${SITE_NAME}' already exists. Skipping creation."
    continue
  fi

  echo "[init-site] Creating site '${SITE_NAME}' with DB_TYPE='${DB_TYPE}' (${DB_HOST}:${DB_PORT})..."

  if [ "$DB_TYPE" = "postgres" ]; then
    bench new-site "$SITE_NAME" \
      --db-type postgres \
      --db-host "$DB_HOST" \
      --db-port "$DB_PORT" \
      --db-root-username postgres \
      --db-root-password "$DB_PASSWORD" \
      --admin-password "$ADMIN_PASSWORD" \
      --install-app erpnext \
      --install-app paams

    # Bật extension pgvector trên database riêng của site
    DB_NAME=$(python3 -c "import json; print(json.load(open('sites/${SITE_NAME}/site_config.json'))['db_name'])")
    echo "[init-site] Enabling pgvector extension on '${DB_NAME}'..."
    PGPASSWORD="$DB_PASSWORD" psql -h "$DB_HOST" -p "$DB_PORT" -U postgres -d "$DB_NAME" -c "CREATE EXTENSION IF NOT EXISTS vector;"
  else
    bench new-site "$SITE_NAME" \
      --mariadb-user-host-login-scope="%" \
      --db-root-password "$DB_PASSWORD" \
      --admin-password "$ADMIN_PASSWORD" \
      --install-app erpnext \
      --install-app paams
  fi

  bench --site "$SITE_NAME" set-config enable_scheduler 1
  bench --site "$SITE_NAME" scheduler enable
  echo "[init-site] Done: http://${SITE_NAME}:${HTTP_PUBLISH_PORT:-8080} (Administrator / ${ADMIN_PASSWORD})"
done

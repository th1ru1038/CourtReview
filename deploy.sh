#!/bin/bash
# Deploy CourtReview to App Engine.
# Builds a temporary app.yaml from app.base.yaml plus the settings in .env.cloud
# (which is git-ignored), deploys, then deletes app.yaml so secrets stay local.
set -euo pipefail
cd "$(dirname "$0")"

set -a; . ./.env.cloud; set +a
for name in DB_NAME DB_USER DB_PASSWORD SESSION_SECRET SQL_CONNECTION \
            MAIL_HOST MAIL_PORT MAIL_USER MAIL_PASSWORD MAIL_FROM; do
  if [ -z "${!name:-}" ]; then
    echo "Missing $name in .env.cloud. Add it and run again." >&2
    exit 1
  fi
done

trap 'rm -f app.yaml' EXIT   # remove the file with secrets, even on failure
umask 077
{
  cat app.base.yaml
  echo ""
  echo "env_variables:"
  for name in DB_NAME DB_USER DB_PASSWORD SESSION_SECRET \
              MAIL_HOST MAIL_PORT MAIL_USER MAIL_PASSWORD MAIL_FROM; do
    value="${!name}"
    printf '  %s: "%s"\n' "$name" "${value//\"/\\\"}"
  done
  printf '  DB_SOCKET: "/cloudsql/%s"\n' "$SQL_CONNECTION"
} > app.yaml

gcloud app deploy app.yaml --project "$GCP_PROJECT" --quiet

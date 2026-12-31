#!/usr/bin/env bash
# Run loadtest.py (10 users x 5 questions) from a temporary pod inside the cluster.
# Saves one row per request in results/.
#
#   scripts/loadtest.sh router    through the llm-d router
#   scripts/loadtest.sh service   through a plain Kubernetes Service
#
# Add --heavy to send one very long question first (step 7):
#   scripts/loadtest.sh router --heavy
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh

case "${1:-}" in
  router)  URL="http://${GUIDE_NAME}-epp" ;;
  service) URL="http://plain-service:8000" ;;
  *) echo "Usage: scripts/loadtest.sh router|service [--heavy]"; exit 1 ;;
esac

case "${2:-}" in
  "")      HEAVY=no;  NAME="step6-$1" ;;
  --heavy) HEAVY=yes; NAME="step7-$1-heavy" ;;
  *) echo "Usage: scripts/loadtest.sh router|service [--heavy]"; exit 1 ;;
esac

OUTPUT=$(kubectl run loadtest --rm -i --restart=Never --image=python:3.13-alpine -n "${NAMESPACE}" \
  --env="URL=${URL}" --env="MODEL=${MODEL}" --env="HEAVY=${HEAVY}" -- python - < scripts/loadtest.py)

FILE="results/${NAME}-$(date +%H%M%S).csv"
echo "${OUTPUT}" | grep '^csv:' | sed 's/^csv://' > "${FILE}"
echo "${OUTPUT}" | grep -v '^csv:'
echo "saved ${FILE}"

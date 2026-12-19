#!/usr/bin/env bash
# Send 10 requests that start with the same ~2k-token text (prefix),
# from a temporary pod inside the cluster.
#
#   scripts/prefix-test.sh router    through the llm-d router
#   scripts/prefix-test.sh service   through a plain Kubernetes Service
set -euo pipefail
source "$(dirname "$0")/env.sh"

case "${1:-}" in
  router)  URL="http://$(kubectl get service "${GUIDE_NAME}-epp" -n "${NAMESPACE}" -o jsonpath='{.spec.clusterIP}')" ;;
  service) URL="http://plain-service:8000" ;;
  *) echo "Usage: scripts/prefix-test.sh router|service"; exit 1 ;;
esac

kubectl run prefix-test --rm -i --restart=Never \
  --image="${CURL_TEST_IMAGE}" -n "${NAMESPACE}" \
  --env="URL=${URL}" --env="MODEL=${MODEL}" \
  -- /bin/sh -c 'P=$(for i in $(seq 1 100); do printf "The llm-d router keeps a conversation on the server that already caches its prefix. "; done)
    for i in $(seq 1 10); do
      curl -sS -o /dev/null -w "request ${i}: HTTP %{http_code}\n" -X POST "${URL}/v1/completions" \
        -H "Content-Type: application/json" \
        -d "{\"model\": \"${MODEL}\", \"prompt\": \"${P} Question ${i}: what is llm-d?\", \"max_tokens\": 16}"
    done'

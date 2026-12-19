#!/usr/bin/env bash
# For each model server pod: requests it finished, and its prefix-cache numbers.
# Read through the Kubernetes API (no port-forward needed).
set -euo pipefail
source "$(dirname "$0")/env.sh"

for pod in $(kubectl get pods -n "${NAMESPACE}" -l "llm-d.ai/guide=${GUIDE_NAME}" -o jsonpath='{.items[*].metadata.name}'); do
  echo "== ${pod}"
  kubectl get --raw "/api/v1/namespaces/${NAMESPACE}/pods/${pod}:8000/proxy/metrics" \
    | grep -E '^vllm:(request_success_total|prefix_cache_(queries|hits)_total)' || true
done

#!/usr/bin/env bash
# Runs loadtest.py in a temporary pod inside the cluster, next to the model server.
# Prints the result and saves it in results/.
#
#   scripts/load.sh <name>    for example: scripts/load.sh step7-4-at-a-time
set -euo pipefail
cd "$(dirname "$0")/.."
NAME="${1:?Usage: scripts/load.sh <name>}"

# Remove the pod of an earlier test that was stopped before the end
kubectl delete pod load -n vllm --ignore-not-found --now

mkdir -p results
FILE="results/${NAME}-$(date +%H%M%S).txt"
echo "20 users are asking questions for 90 seconds..."
# "python -" means: read the program from the input (the < at the end)
kubectl run load --rm -i --quiet --restart=Never --image=python:3.14-slim -n vllm \
  -- python - "$NAME" < scripts/loadtest.py | tee "$FILE"
echo "saved $FILE"

#!/usr/bin/env bash
# The line grows slowly: one new user every 10 seconds, up to 20 users.
# Every user asks a question, waits for the answer, and asks again.
# Stops after 5 minutes, or when you press Ctrl+C.
set -euo pipefail

cleanup() { kubectl delete pod load -n llm-app --ignore-not-found --now > /dev/null; }
cleanup            # a pod left from an earlier test
trap cleanup EXIT

kubectl run load --rm -i --restart=Never --image=curlimages/curl -n llm-app --command -- sh <<'POD'
END=$(( $(date +%s) + 300 ))
BODY='{"model": "Qwen/Qwen3-32B", "messages": [{"role": "user", "content": "What is a pod?"}], "max_tokens": 150, "ignore_eos": true}'
for user in $(seq 20); do
  echo "user $user is here"
  while [ $(date +%s) -lt $END ]; do
    curl -s -o /dev/null http://model-server:8000/v1/chat/completions \
      -H "Content-Type: application/json" -d "$BODY" || sleep 1
  done &
  sleep 10
done
echo "all 20 users are here, they keep asking until the 5 minutes are over"
wait
POD

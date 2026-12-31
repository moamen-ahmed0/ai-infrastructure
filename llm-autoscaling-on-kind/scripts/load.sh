#!/usr/bin/env bash
# 20 users ask questions for 90 seconds, from a temporary pod inside the cluster.
# Prints how long the answers took and how many pods there were. Saves it in results/.
#
#   scripts/load.sh <name>    for example: scripts/load.sh step5-cpu
set -euo pipefail
cd "$(dirname "$0")/.."
NAME="${1:?Usage: scripts/load.sh <name>}"
NAMESPACE=llm-autoscaling
TMP=$(mktemp -d)

# In the background: every 2 seconds, save the time and the number of ready pods
while true; do
  READY=$(kubectl get deployment model-server -n "$NAMESPACE" -o jsonpath='{.status.readyReplicas}' || true)
  echo "$(date +%s) ${READY:-0}"
  sleep 2
done > "$TMP/pods" &
WATCHER=$!
trap 'kill $WATCHER; wait $WATCHER 2>/dev/null || true; rm -rf "$TMP"' EXIT

echo "20 users are asking questions for 90 seconds..."
kubectl run load --rm -i --restart=Never --image=curlimages/curl -n "$NAMESPACE" --command -- sh <<'POD' |
echo start
END=$(( $(date +%s) + 90 ))
BODY='{"model": "Qwen/Qwen3-32B", "messages": [{"role": "user", "content": "What is a pod?"}], "max_tokens": 150, "ignore_eos": true}'
for user in $(seq 20); do
  while [ $(date +%s) -lt $END ]; do
    curl -s -o /dev/null -w "answer %{http_code} %{time_total}\n" http://model-server:8000/v1/chat/completions \
      -H "Content-Type: application/json" -d "$BODY" || sleep 1
  done &
done
wait
POD
while read -r line; do
  if [ "$line" = start ]; then date +%s > "$TMP/start"; fi
  echo "$line"
done > "$TMP/answers"

mkdir -p results
FILE="results/${NAME}-$(date +%H%M%S).txt"
{
  echo "test: $NAME"
  awk '$1 == "answer" && $2 == 200 {n++; sum += $3; if ($3 > max) max = $3}
       $1 == "answer" && $2 != 200 {failed++}
       END {printf "questions answered: %d (failed: %d)\n", n, failed
            if (n) printf "average answer time: %.1f s\nslowest answer: %.1f s\n", sum / n, max}' "$TMP/answers"
  awk -v start="$(cat "$TMP/start")" '
       $1 <= start {first = $2}
       $2 > most {most = $2}
       $1 > start && $2 > first && !new {new = $1 - start}
       END {printf "pods: %d at the start, %d at most\n", first, most
            if (new) printf "first new pod ready after: %d s\n", new; else print "first new pod ready after: no new pod"}' "$TMP/pods"
} | tee "$FILE"
echo "saved $FILE"

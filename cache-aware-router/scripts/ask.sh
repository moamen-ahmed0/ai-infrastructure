#!/usr/bin/env bash
# Send one prompt to llama-server and show the speed numbers (timings).
#
#   scripts/ask.sh "What is Kubernetes?"     a short prompt
#   scripts/ask.sh --long                    the long prompt (prompts/long.txt)
#   scripts/ask.sh --long "What is a pod?"   the long prompt + a question
#
# Uses port 8081. Another port: PORT=8082 scripts/ask.sh ...
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ "${1:-}" == "--long" ]]; then
  prompt="$(cat prompts/long.txt)"
  if [[ -n "${2:-}" ]]; then
    prompt+=$'\n'"Question: $2"
  fi
else
  prompt="${1:?Usage: scripts/ask.sh \"prompt\"  or  scripts/ask.sh --long [\"question\"]}"
fi

jq -n --arg p "$prompt" '{prompt: $p, n_predict: 64}' \
  | curl -s "localhost:${PORT:-8081}/completion" -d @- \
  | jq .timings

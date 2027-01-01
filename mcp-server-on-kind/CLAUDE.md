# CLAUDE.md

Learning project: a small read-only MCP server, so an AI assistant can look at Prometheus and a local kind cluster. Read [README.md](README.md) first.

## Tests

When the owner asks a question about the cluster (for example "why is the line growing?"), it's a test of the MCP server:

- Use only the `cluster-reader` tools (in step 10: `cluster-reader-http`). Don't use the terminal or `kubectl`.
- Don't read the files in this folder to find the answer.
- Answer from the numbers you see, in short simple English.

## Setup

- Mac with Docker Desktop, kind, kubectl, helm and uv. No NVIDIA GPU, and kind can't use the Mac's Apple GPU.
- kind cluster `mcp-server`. The app runs in the namespace `llm-app`, Prometheus in `monitoring`.
- `server.py` runs on the Mac over stdio. It uses `reader.kubeconfig` (made by a script, never pushed) and Prometheus on `localhost:9090`.
- In step 10 the same file runs as a pod, over HTTP, with the token of its ServiceAccount.
- Previous project: [../llm-autoscaling-on-kind](../llm-autoscaling-on-kind/)

## Rules

- The owner runs the steps. Don't create the cluster or apply anything unless asked.
- Keep it simple: small files, clear names, short comments, short simple English.
- Every tool in `server.py` only looks. Never add one that changes something.
- After a test, add the full results to `docs/results.md` and the short table in README.md.

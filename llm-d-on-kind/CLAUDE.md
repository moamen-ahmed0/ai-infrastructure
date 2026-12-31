# CLAUDE.md

Learning project: run the llm-d router on a local kind cluster with the vLLM simulator, and compare it with a plain Kubernetes Service. It follows llm-d's "optimized baseline" guide, simulator version. Read [README.md](README.md) and [docs/steps.md](docs/steps.md) first.

## Setup

- Mac with Docker Desktop, kind, kubectl and helm. No GPU.
- llm-d repo cloned at `~/Desktop/projects/llm-d` (outside this repo). `scripts/env.sh` points to it.
- kind cluster `llm-d`, namespace `llm-d-optimized-baseline`.
- Model servers: 2 pods of `llm-d-inference-sim`, model name `Qwen/Qwen3-32B` (simulated).
- The user's shell is zsh: don't put `-f <file>` inside one variable, because zsh doesn't split it. Write the flags out.
- Previous project: [../cache-aware-router](../cache-aware-router/) (the same ideas, built by hand).

## Code

- `scripts/env.sh`: settings for every step (`source` it).
- `scripts/prefix-test.sh`: 10 requests with the same long start, through `router` or `service`.
- `scripts/pod-stats.sh`: requests and prefix-cache numbers per model server pod.
- `scripts/loadtest.sh`: 10 users x 5 questions, through `router` or `service` (runs `loadtest.py` in a pod). `--heavy` adds one very long question.
- `k8s/`: our own Kubernetes files.
- `docs/images/`: the diagrams in `docs/diagrams.md` (SVG).

## Rules

- Use the guide's files from the llm-d clone; don't copy them into this repo.
- llm-d changes often: check commands against the current guide before changing them.
- Keep it simple. This is for learning: small scripts, clear names, short comments.
- Write docs in short, simple English.
- After a test run, add the full numbers to `docs/results.md` and the short table in README.md.
- Stop only what you started. Delete the kind cluster when done.

# CLAUDE.md

Learning project: compare 3 ways to route chat requests to LLM servers: round-robin, cache-aware and load-aware. Read [README.md](README.md) and [docs/steps.md](docs/steps.md) first.

## Setup

- Mac with Apple Silicon, no NVIDIA GPU.
- Model servers run with `llama-server` (llama.cpp) **directly on the Mac, not in Docker**. Docker on a Mac can't use the GPU.
- Model: `ggml-org/gemma-3-1b-it-GGUF`
- Servers: ports 8081, 8082 and 8083, started with `--parallel 1 -c 8192`
- Python: use `uv` for running scripts and adding packages.

## Code

- `scripts/ask.sh`: sends one prompt to a server and prints its timings.
- `router/router.py`: one proxy with 3 modes: `round-robin`, `cache-aware`, `load-aware`.
- `loadtest/loadtest.py`: fake users chatting with the router. Saves one row per request to `results/` as CSV.
- Measure with the `timings` field that `llama-server` returns:
  - `prompt_n`: tokens it had to read
  - `prompt_ms`: time to first token
  - `predicted_per_token_ms`: time per output token

## Rules

- Keep it simple. This is for learning: small scripts, few packages, clear names.
- Add short comments that explain the AI infra idea behind the code (KV cache, prefill, load).
- Write docs in short, simple English.
- After a test run, add the full numbers to `docs/results.md` and the short table in README.md.
- Result files are named `step<N>-<router mode>-ram-<on|off>-<time>.csv`.
- Stop only the servers you started, by their process ID.

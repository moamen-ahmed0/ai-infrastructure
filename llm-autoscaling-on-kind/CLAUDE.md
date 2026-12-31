# CLAUDE.md

Learning project: autoscale simulated LLM servers on a local kind cluster, first on CPU, then on the number of requests with KEDA, then with the llm-d router in front. Read [README.md](README.md) and [docs/steps.md](docs/steps.md) first.

## Setup

- Mac with Docker Desktop, kind, kubectl and helm. No GPU.
- kind cluster `llm-autoscaling`, namespace `llm-autoscaling`.
- Model server: `llm-d-inference-sim`, 4 requests at a time per pod.
- Previous project: [../llm-d-on-kind](../llm-d-on-kind/)

## Rules

- The owner runs the steps. Don't create the cluster or apply anything unless asked.
- Keep it simple: small files, clear names, short comments, short simple English.
- After a test, add the full numbers to `docs/results.md` and the short table in README.md.

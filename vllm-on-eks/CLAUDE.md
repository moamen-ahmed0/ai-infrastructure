# CLAUDE.md

Learning project: real vLLM with a real model on a rented GPU (AWS EKS), and a comparison with the simulator. Read [README.md](README.md) and [docs/steps.md](docs/steps.md) first.

## This project costs money

- The owner runs every step. Never create, scale or delete anything on AWS unless asked.
- Never leave the cluster running. At the end of a session, remind the owner of step 11.
- The repo is public: no account numbers, emails or keys in files or results.

## Setup

- AWS, region `us-east-1`. Cluster `vllm`, namespace `vllm`, one `g4dn.xlarge` Spot machine (NVIDIA T4, 16 GB). Lowest cost is a rule: never more than one machine.
- Model server: `vllm/vllm-openai:v0.36.0` with `Qwen/Qwen3-1.7B`. It's called `model-server`, like in the other projects.
- Don't call the Service `vllm`: Kubernetes would then set `VLLM_PORT` in the pod, and vLLM reads that.
- The load test is the same as in [../llm-autoscaling-on-kind](../llm-autoscaling-on-kind/): 20 users, 90 seconds, 150 tokens.
- Previous project: [../mcp-server-on-kind](../mcp-server-on-kind/)

## Rules

- Keep it simple: small files, clear names, short comments, short simple English.
- The owner is learning Python: in scripts, say the purpose of each part first, then the technical word in brackets.
- After a test, add the full numbers to `docs/results.md` and the short tables in README.md. Use only the owner's own runs.

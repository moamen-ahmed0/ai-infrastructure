# AI Infrastructure

Hands-on projects for learning how LLMs are served: KV cache, batching, routing, autoscaling, Kubernetes and MCP.

## Projects

| # | Project | What it shows |
| --- | --- | --- |
| 1 | [cache-aware-router](cache-aware-router/) | Why round-robin is bad for LLMs, and a router that fixes it |
| 2 | [llm-d-on-kind](llm-d-on-kind/) | The real llm-d router on Kubernetes (kind), with simulated GPUs |
| 3 | [llm-autoscaling-on-kind](llm-autoscaling-on-kind/) | Add and remove LLM servers by the number of requests, not CPU |
| 4 | [mcp-server-on-kind](mcp-server-on-kind/) | An AI assistant that can look at Prometheus and the cluster, but not change anything |
| 5 | [vllm-on-eks](vllm-on-eks/) (to do) | A real model on a rented GPU (AWS): real speed, real loading time, and a comparison with the simulator |

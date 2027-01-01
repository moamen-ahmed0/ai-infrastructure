# AI Infrastructure

Hands-on projects for learning how LLMs are served: KV cache, batching, routing, autoscaling, Kubernetes and MCP.

## Projects

| Project | What it shows |
| --- | --- |
| [cache-aware-router](cache-aware-router/) | Why round-robin is bad for LLMs, and a router that fixes it |
| [llm-d-on-kind](llm-d-on-kind/) | The real llm-d router on Kubernetes (kind), with simulated GPUs |
| [llm-autoscaling-on-kind](llm-autoscaling-on-kind/) | Add and remove LLM servers by the number of requests, not CPU |
| [mcp-server-on-kind](mcp-server-on-kind/) (to do) | An AI assistant that can look at Prometheus and the cluster, but not change anything |

# AI Infrastructure

Hands-on projects for learning how LLMs are served: KV cache, batching, routing, autoscaling, Kubernetes and MCP.

## Projects

### LLM serving

| # | Project | What it shows |
| --- | --- | --- |
| 1 | [cache-aware-router](cache-aware-router/) | Why round-robin is bad for LLMs, and a router that fixes it |
| 2 | [llm-d-on-kind](llm-d-on-kind/) | The real llm-d router on Kubernetes (kind), with simulated GPUs |
| 3 | [llm-autoscaling-on-kind](llm-autoscaling-on-kind/) | Add and remove LLM servers by the number of requests, not CPU |
| 4 | [vllm-on-eks](vllm-on-eks/) (TODO) | A real model on a rented GPU (AWS): real speed, real loading time, and a comparison with the simulator |

### MCP

| # | Project | What it shows |
| --- | --- | --- |
| 5 | [mcp-server-on-kind](mcp-server-on-kind/) | An AI assistant that can look at Prometheus and the cluster, but not change anything |
| 6 | mcp-server-with-a-login (TODO) | Only the right people can use the MCP server, with a login (Keycloak) |
| 7 | mcp-server-with-private-data (TODO) | Each person sees only their own data |
| 8 | mcp-gateway-for-many-tools (TODO) | One MCP server for many systems, and changes are off by default |
| 9 | production-ready-mcp-gateway (TODO) | Run it like a real service: audit log, alerts, an off switch, and updates from Git |

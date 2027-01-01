# Read-only MCP server on kind

**Status:** Ready to run

Give an AI assistant 4 small tools to look at Prometheus and the cluster, then ask it: "why is the line growing?" It runs on a Mac with simulated GPUs.

## The problem

Users wait in line, and you want to know why. You open the charts, list the pods, read the events, and put the answer together yourself. An AI assistant could do that for you, but you don't want it to **change** or delete anything by mistake.

## The fix

A small **MCP server**: a program that gives the AI tools that only look. The cluster also refuses every change from it, because its user has read-only permissions (**RBAC**).

## To do

Commands: [Steps](docs/steps.md)

- [ ] 1. Create the cluster
- [ ] 2. Start one model server
- [ ] 3. Install Prometheus
- [ ] 4. Make a read-only user
- [ ] 5. Try the MCP server without an AI
- [ ] 6. Connect the AI assistant
- [ ] 7. Ask: "why is the line growing?"
- [ ] 8. Ask again, with a hidden problem
- [ ] 9. Ask it to change something
- [ ] 10. Move the MCP server into the cluster
- [ ] 11. Clean up

## Docs

- [Steps](docs/steps.md): the commands for each step
- [New knowledge](docs/knowledge.md): new tools and ideas (MCP, tools in Python, RBAC, events, running it in the cluster)
- [Diagrams](docs/diagrams.md): how it works, in pictures
- [Results](docs/results.md): full results of every test
- [Summary](docs/summary.md): what we built, best practices

From other projects: [Prometheus](../llm-autoscaling-on-kind/docs/knowledge.md#prometheus) · [the vLLM simulator, kind and Helm](../llm-d-on-kind/docs/knowledge.md)

Official docs: [MCP](https://modelcontextprotocol.io) · [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) · [Kubernetes RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) · [MCP in Claude Code](https://code.claude.com/docs/en/mcp)

## Folders

```
server.py   the MCP server: 4 tools
.mcp.json   tells Claude Code how to start it
Dockerfile  the MCP server as an image (step 10)
docs/       steps, new knowledge, diagrams, results, summary
k8s/        Kubernetes files
  model-server.yaml        step 2
  monitoring-values.yaml   step 3
  pod-monitor.yaml         step 3
  read-only.yaml           step 4
  need-gpu.yaml            step 8
  mcp-server.yaml          step 10
scripts/
  make-kubeconfig.sh       step 4
  try_tools.py             step 5
  load.sh                  step 7
results/    test output
```

## Results

- Step 6 works: with only `list_pods`, the AI found 1 pod, running and ready.
- Step 7 works: the AI found that 1 pod can answer only 4 requests at a time, so the rest wait.
- Step 8 works: with the load running, 4 pods were enough, so there was no line. The AI also found 3 pods Pending because they ask for a GPU the machine doesn't have.
- Step 9 works: asked to fix it, the AI changed nothing and told you the command to run.
- Step 10 works: over HTTP, from a pod in the cluster, `list_pods` found 6 pods running and ready, the 5 model servers and the `mcp-server` pod itself.

Details: [Results](docs/results.md)

| | One pod (step 7) | Hidden problem (step 8) | Change something (step 9) |
| --- | --- | --- | --- |
| Did it find the right answer? | Yes | Yes | Yes, it changed nothing |
| Tools it used | all 4 | all 4 | `list_deployments`, `list_pods` |
| Time to answer | | | |

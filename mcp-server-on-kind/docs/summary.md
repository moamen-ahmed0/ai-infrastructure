# Summary

## What we built

A small MCP server with 4 tools. An AI assistant uses them to look at Prometheus and the cluster, and to explain why users wait. It can't change anything.

## What we learned

Fill this in after the tests. Numbers: [results.md](results.md)

## Best practices

- **Make it safe in the cluster, not in the prompt.** "Please don't delete anything" is only a wish. RBAC refuses it every time.
- **Give the AI its own user.** Never give it your admin access.
- **Give only what it needs.** Ours can't read secrets, or other namespaces.
- **Use tokens that expire.** On the Mac, ours works for 24 hours. In the cluster, Kubernetes renews it. Never push a token to GitHub.
- **Few tools, with clear descriptions.** The AI chooses a tool by reading its description.
- **Short answers from the tools.** Send the 12 values it needs, not thousands of lines.
- **Say what went wrong.** "Is the port-forward running?" helps you and the AI more than "error".
- **Check the answer.** The AI can be wrong, so look at the numbers it used.

## How real tools do it

- There are ready MCP servers for [Kubernetes](https://github.com/containers/kubernetes-mcp-server) and [Grafana](https://github.com/grafana/mcp-grafana) (it can also ask Prometheus). Both have a read-only setting.
- A team usually runs one MCP server inside the cluster, over HTTP with a login. In step 10 we do the same, but without the login.

## What we don't test

- **A login for the MCP server.** In step 10, any pod in the cluster can use it.
- **Prometheus has no read-only user here.** Our tool only asks questions, but it can see the numbers of all namespaces.
- **A real problem in production** is harder: more pods, more noise, and more than one cause.

## Next

**Real vLLM on a rented GPU:** run the same tests with a real model and real loading times.

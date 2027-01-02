# Summary

## What we built

A small MCP server with 4 tools. An AI assistant uses them to look at Prometheus and the cluster, and to explain why users wait. It can't change anything.

## What we learned

1. **The AI found the real reason (step 7).** It used all 4 tools: 1 pod was full with 4 requests, 7 were waiting, and there was no autoscaler.
2. **It didn't just believe the question (step 8).** We asked "why is the line growing?", and it said there is no line, because 4 pods share the work.
3. **Good numbers can hide a problem (step 8).** Nobody waited, but 3 new pods were Pending: no GPU. Only the pods and the events showed it.
4. **Kubernetes keeps old pods during an update.** 4 old pods kept working while the new ones couldn't start, so the users noticed nothing.
5. **Read-only worked (step 9).** We asked it to fix the problem. It changed nothing and gave us the right command. We ran it, and got 5 ready pods and no line.
6. **The same server works in both places (step 10).** In the cluster, only the connection and the token are different.

Numbers: [results.md](results.md)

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

## For staging or production

Our server is fine for a test on your Mac. For a real team, it needs 5 locks. We only have the first one:

1. **Permissions:** read-only, one namespace, no secrets. We have this.
2. **Login:** only the right people can use it, with the company login (OAuth) and HTTPS.
3. **Network:** a **NetworkPolicy**, so only the gateway can reach the pod.
4. **Data:** the AI sees only the namespaces it needs, also in Prometheus. Everything the tools return goes to the AI company, so never put passwords in a Deployment's `args`.
5. **Logs:** save who used which tool, and when.

The **gateway** is the front door of the cluster, such as [Envoy Gateway](https://gateway.envoyproxy.io). It does the HTTPS and checks the login, so `server.py` stays small:

```
Claude Code ──HTTPS──▶ gateway ──▶ mcp-server ──▶ Kubernetes, Prometheus
```

Also: read settings such as the namespace from environment variables, build and scan the image in CI, and run 2 pods. Try it in staging first. **No login yet? Then no public address.**

## What we didn't test

- **All 4 tools over HTTP.** In step 10 we asked one question, and it used only `list_pods`.
- **How long an answer takes.**
- **A login for the MCP server.** In step 10, any pod in the cluster can use it.
- **Prometheus has no read-only user here.** Our tool only asks questions, but it can see the numbers of all namespaces.
- **A real problem in production** is harder: more pods, more noise, and more than one cause.

## Next

**Real vLLM on a rented GPU:** run the same tests with a real model and real loading times.

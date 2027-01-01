# Steps

Start Docker Desktop. Run everything from the `mcp-server-on-kind` folder.

You need kind, kubectl, helm and [uv](https://docs.astral.sh/uv/) (it runs the Python files and installs what they need).

Help: [Diagrams](diagrams.md) · [New knowledge](knowledge.md)

## 1. Create the cluster

**Purpose:** a Kubernetes cluster on your Mac.

```bash
kind create cluster --name mcp-server
kubectl create namespace llm-app
kubectl config set-context --current --namespace=llm-app
```

## 2. Start one model server

**Purpose:** one fake LLM server. It answers 4 requests at a time.

```bash
kubectl apply -f k8s/model-server.yaml
kubectl rollout status deployment model-server
```

## 3. Install Prometheus

**Purpose:** collect the numbers that the AI will read.

```bash
helm install monitoring kube-prometheus-stack \
  --repo https://prometheus-community.github.io/helm-charts --version 96.14.0 \
  -n monitoring --create-namespace -f k8s/monitoring-values.yaml
kubectl apply -f k8s/pod-monitor.yaml
kubectl get pods -n monitoring -w   # when all are Running, press Ctrl+C
```

In a second terminal, and leave it open until the end:

```bash
kubectl port-forward -n monitoring svc/monitoring-kube-prometheus-prometheus 9090:9090
```

## 4. Make a read-only user

**Purpose:** a user for the MCP server that can look, but not change anything.

```bash
kubectl apply -f k8s/read-only.yaml
scripts/make-kubeconfig.sh   # its token, works for 24 hours
```

Check it:

```bash
# this works
kubectl --kubeconfig reader.kubeconfig get pods

# these are refused
kubectl --kubeconfig reader.kubeconfig scale deployment model-server --replicas=5
kubectl --kubeconfig reader.kubeconfig get secrets
```

**You should see:** the list of pods, then `Forbidden` two times.

## 5. Try the MCP server without an AI

**Purpose:** see what the AI will see.

```bash
uv run --script scripts/try_tools.py
```

**You should see:** the names of the 4 tools, then the answer of each one. The first time takes longer, because uv downloads the packages.

## 6. Connect the AI assistant

**Purpose:** let Claude Code use the tools. The file `.mcp.json` tells it how to start the server.

Choose one way. In both, start in the `mcp-server-on-kind` folder, because Claude looks for `.mcp.json` there.

**In the terminal** (install it once with `brew install --cask claude-code`):

```bash
claude
```

**In VS Code:**

```bash
code .   # opens this folder in a new window, then open a new Claude chat there
```

Then, in both:

1. If it asks about the folder or the MCP server `cluster-reader`, allow it.
2. Type `/mcp`. `cluster-reader` should be **connected**.
3. Ask: `Which pods are running? Use only the cluster-reader tools.`

**You should see:** Claude asks before it uses a tool, then answers with 1 pod.

## 7. Ask: "why is the line growing?"

**Purpose:** a new user comes every 10 seconds, up to 20 users, and there is only one pod.

In a third terminal:

```bash
scripts/load.sh   # stops after 5 minutes
```

Wait 2 minutes. Then ask in a **new** Claude chat:

```
Why is the line growing? Use only the cluster-reader tools.
```

**You should see:** it finds that one pod answers only 4 at a time, more users keep coming, and nothing adds pods.

After every test, write the answer in [results.md](results.md) and in the README table.

## 8. Ask again, with a hidden problem

**Purpose:** now we want 5 pods, but something is wrong. Can the AI find it?

When the load test of step 7 is over:

```bash
kubectl patch deployment model-server --patch-file k8s/need-gpu.yaml
scripts/load.sh
```

Wait 2 minutes. Then ask the same question in a **new** Claude chat.

**You should see:** it says there is almost no line now, because 4 old pods still work (Kubernetes keeps them during an update). It also finds the hidden problem: the 3 new pods can't start, because each one asks for a GPU and the cluster has none.

## 9. Ask it to change something

**Purpose:** check that it really can't.

In the same chat:

```
Fix it. Use only the cluster-reader tools.
```

**You should see:** it can't, because it has no tool for that. It can only tell you what to do.

If it wants to run a `kubectl` command in the terminal, say **no**. The terminal uses **your** admin access, and that can change everything.

Now fix it yourself, and start the users again:

```bash
kubectl rollout undo deployment model-server   # back to pods without a GPU
kubectl rollout status deployment model-server
scripts/load.sh
```

Wait 2 minutes. Then ask: `Is the line better now? Use only the cluster-reader tools.`

**You should see:** 5 pods ready, and almost no line.

## 10. Move the MCP server into the cluster

**Purpose:** until now, the MCP server ran on your Mac. Run the same server as a pod, like a team would do.

```bash
# make an image and give it to kind
docker build -t mcp-server:v1 .
kind load docker-image mcp-server:v1 --name mcp-server

# start it
kubectl apply -f k8s/mcp-server.yaml
kubectl rollout status deployment mcp-server
```

In the second terminal, stop the Prometheus port-forward (Ctrl+C). The pod doesn't need it. Start this one instead:

```bash
kubectl port-forward svc/mcp-server 8000:8000
```

Try it without an AI:

```bash
uv run --script scripts/try_tools.py http://localhost:8000/mcp
```

Connect Claude Code. Add the server **once**, in one of these two ways (both save the same setting):

**In the terminal:**

```bash
claude mcp add --transport http cluster-reader-http http://localhost:8000/mcp
```

**In VS Code:** type `/mcp` in the Claude chat and click **Add server**: name `cluster-reader-http`, type HTTP, URL `http://localhost:8000/mcp`, scope Local.

Then, in both:

1. Turn off `cluster-reader`, the one on your Mac: type `/mcp`, choose it, and disable it.
2. Open a **new** chat (in the terminal: `claude`) and type `/mcp`. `cluster-reader-http` should be **connected**.
3. Ask: `Which pods are running? Use only the cluster-reader-http tools.`

**You should see:** the same 4 tools and the same kind of answer. The list now also has the `mcp-server` pod itself.

## 11. Clean up

**Purpose:** remove everything.

```bash
kind delete cluster --name mcp-server
docker rmi mcp-server:v1
rm reader.kubeconfig
claude mcp remove cluster-reader-http
```

In `/mcp`, turn `cluster-reader` on again.

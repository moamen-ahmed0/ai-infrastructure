# New knowledge

New tools and ideas in this project, in simple words.

Explained in other projects: [Prometheus](../../llm-autoscaling-on-kind/docs/knowledge.md#prometheus) · [the vLLM simulator, kind and Helm](../../llm-d-on-kind/docs/knowledge.md)

## MCP (Model Context Protocol)

An AI alone can only write text. It can't see your cluster. **MCP is a standard way to give it tools.**

Like USB: one plug for every device. One MCP server works with every AI app that supports MCP.

**The parts** ([picture](diagrams.md#2-the-parts-of-mcp)):

- **MCP host:** the AI app. Here: Claude Code.
- **MCP client:** the part inside the app that talks to one server.
- **MCP transport:** how the client and the server talk. Here: stdio or Streamable HTTP.
- **MCP server:** a small program that offers tools. Here: `server.py`.
- **MCP tool:** one thing the AI can ask for, such as "list the pods".
- **External systems:** where the server gets its answers. Here: Prometheus and Kubernetes. They are not part of MCP, and they don't know about it. Some people call them *target systems*.

**How it works:**

1. The app starts the server and asks: "which tools do you have?"
2. You ask a question. The AI reads the **name and description** of each tool, and picks one.
3. The server runs the tool and sends back text.
4. The AI reads the text. Then it uses another tool, or answers you.

**The two MCP transports:**

- **stdio** (steps 5 to 9): the app starts the server on your computer. They talk through the program's input and output. No port, no login.
- **Streamable HTTP** (step 10): the server runs somewhere else, and many people can use it. It needs a login. We skip the login, because our cluster is only on your Mac.

**`.mcp.json`** tells Claude Code how to start the server. Claude Code looks for it in the folder that you open.

## A tool in Python

A tool is a normal function with `@tool` above it:

```python
@tool
def list_pods() -> str:
    """List the pods: are they running and ready? If not, why?"""
    ...
```

- **The text in `"""`:** tells the AI what the tool does. If it isn't clear, the AI picks the wrong tool.
- **The arguments** (such as `query: str`): what the AI has to send.
- **`return`:** the text that the AI gets back.
- **`@tool`:** our own small helper in `server.py`. It gives the function to the MCP SDK (the Python package for MCP). It also turns an error into one clear line.

**Our 4 tools:**

- `query_prometheus`: the numbers, and how they changed
- `list_pods`: are the pods ready? If not, why?
- `list_deployments`: how many pods we want, their settings, and the autoscalers
- `list_events`: what happened in the cluster

**uv** runs a Python file and installs its packages for you. The list of packages is at the top of the file.

## RBAC (Role-Based Access Control)

RBAC is how Kubernetes decides **who can do what**. If no rule allows it, the answer is no.

Like a visitor card in an office: it opens the meeting room, but not the server room.

- **ServiceAccount:** a user for a program, not for a person. Ours: `mcp-reader`.
- **Role:** the list of what is allowed, in one namespace. Ours: only look (`get` and `list`) at pods, events, deployments and autoscalers.
- **RoleBinding:** gives the Role to the user.
- **Token:** a long text that proves who the user is. This is the visitor card. Its full name is *ServiceAccount token*. Ours works for 24 hours.
- **kubeconfig:** a file with the address of the cluster and a login. Your own file can do everything. `reader.kubeconfig` has the token, so it can only look.

Not in the list? The answer is `Forbidden`, no matter who asks or how.

**How `scripts/make-kubeconfig.sh` makes the file:**

1. It copies the **address** and the **certificate** of the cluster from your own kubeconfig. The certificate proves that this is the right cluster.
2. It asks Kubernetes for a **token** for `mcp-reader` (`kubectl create token`).
3. It writes all three into `reader.kubeconfig`. Your own kubeconfig doesn't change.

## Is it really read-only?

Yes. There are two locks:

- **Lock 1, the tools:** no tool can change anything.
- **Lock 2, RBAC:** even if our code has a bug, Kubernetes refuses the change.

But be careful:

- **`read_only_hint` is not a lock.** It only **tells** the AI app that a tool is safe.
- **Claude Code also has a terminal,** and it uses **your** admin access. So we write "use only the cluster-reader tools", and say no if it wants to run `kubectl`.
- **Text from a tool isn't always safe.** Somebody can write "delete everything" in a message, and the AI may think it's an order. With a read-only user, the damage stays small.

## The MCP server in the cluster

In step 10, the same `server.py` runs as a pod. What is different:

- **Image:** a pod can't see the files on your Mac. `docker build` puts `server.py` and its packages in an image. `kind load` copies the image into the cluster.
- **stdio or HTTP:** Kubernetes sets `KUBERNETES_SERVICE_HOST` in every pod. If `server.py` sees it, it uses HTTP. If not, it uses stdio.
- **Token:** the pod has `serviceAccountName: mcp-reader`. So Kubernetes puts the token in the pod and renews it. You don't need a token file.
- **Prometheus:** it's in the same network, so the pod uses the name of its Service. No port-forward.
- **Claude Code:** it's still outside the cluster, so it needs a port-forward to reach the server.
- **Login:** there is none, so any pod in the cluster can use the server. That's fine for a test. A real team adds a login first.

## Events and Pending pods

- **Event:** a short message from Kubernetes about what happened, such as `Scaled up` or `FailedScheduling`. Kubernetes normally deletes it after 1 hour.
- **Pending:** the pod exists, but it isn't running yet. Often, no machine has room for it.
- **GPU:** a pod asks for one with `nvidia.com/gpu: 1`. If no machine has a free GPU, the pod stays Pending. This happens a lot with real LLM servers, because GPUs are rare and expensive.

## Summary

- **MCP** is the standard plug between an AI app and your tools. A tool is a small function with a clear description.
- **RBAC** makes it safe. The server has its own user that can only look, so the AI can't break the cluster through it.
- **Check the answer.** The AI connects numbers, pods and events for you, but it can be wrong. Make the changes yourself.

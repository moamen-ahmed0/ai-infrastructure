# New knowledge

New tools and ideas in this project, explained simply. ([Prometheus](../../llm-autoscaling-on-kind/docs/knowledge.md#prometheus) is explained in the autoscaling project. The vLLM simulator, kind and Helm are explained in [llm-d-on-kind](../../llm-d-on-kind/docs/knowledge.md).)

## MCP (Model Context Protocol)

A standard way to give an AI assistant **tools**. Without tools, an AI can only write text. It can't see your cluster.

Like USB: one kind of plug, so any device works with any computer. With MCP, one server works with any AI app that supports it.

- **MCP client:** the AI app. Here: Claude Code.
- **MCP server:** a small program that offers tools. Here: `server.py`.
- **Tool:** one thing the AI can ask for, such as "list the pods".

How it works:

1. The app starts the server and asks: "which tools do you have?"
2. You ask a question. The AI picks a tool by reading its **name and description**.
3. The server runs the tool and sends back text.
4. The AI reads it, and uses another tool or answers you.

**Two ways to connect:**

- **stdio:** the app starts the server on your computer, and they talk through its input and output. We use this one in steps 5 to 9. There is no port and no login.
- **HTTP:** the server runs somewhere else, and many people can use it. It needs a login. We try it in step 10, without a login, because the cluster is only on your Mac.

`.mcp.json` tells Claude Code how to start the server. Claude Code reads it from the folder that you open.

## A tool in Python

A tool is a normal function with `@tool` above it:

```python
@tool
def list_pods() -> str:
    """List the pods: are they running and ready? If not, why?"""
    ...
```

- **The text in `"""`** is for the AI. If it isn't clear, the AI picks the wrong tool.
- **The arguments** (such as `query: str`) tell the AI what to send.
- **`return`** is the text that the AI reads.
- **`@tool`** is our own small helper in `server.py`. It gives the function to the MCP SDK, and turns errors into one clear line.

Our 4 tools:

- `query_prometheus`: numbers, and how they changed
- `list_pods`: are the pods ready? If not, why?
- `list_deployments`: how many pods we want, their settings, and the autoscalers
- `list_events`: what happened in the cluster

**uv** runs a Python file and installs what it needs. The list of packages is at the top of the file, so there is nothing to install by hand.

## RBAC (Role-Based Access Control)

How Kubernetes decides who can do what. Everything is refused, unless a rule allows it.

Like a visitor card in an office: it opens the door to the meeting room, but not to the server room.

- **ServiceAccount:** a user for a program, not for a person. Ours is `mcp-reader`.
- **Role:** a list of what is allowed, in one namespace. Ours: `get` and `list` for pods, events, deployments and autoscalers.
- **RoleBinding:** gives the Role to the user.
- **Token:** a long text that proves who the user is, like the visitor card. The full name is *ServiceAccount token*. Ours stops working after 24 hours.
- **kubeconfig:** a file with the address of the cluster and a login (here: the token). Yours can do everything. `reader.kubeconfig` can only look.

If it isn't in the list, the answer is `Forbidden`, no matter who asks or how.

**How `scripts/make-kubeconfig.sh` makes the file:**

1. It reads the **address** of the cluster and its **certificate** from your own kubeconfig. The certificate proves that we are talking to the right cluster.
2. It asks Kubernetes for a **token** for `mcp-reader`, with `kubectl create token`. It works for 24 hours.
3. It writes the address, the certificate and the token into one file: `reader.kubeconfig`. Your own kubeconfig doesn't change.

## Is it really read-only?

- **Lock 1, the tools:** there is no tool that changes something.
- **Lock 2, RBAC:** even with a bug in our code, Kubernetes refuses the change.
- **Not a lock:** `read_only_hint` in the code. It only **tells** the AI app that a tool is safe.
- **Be careful:** Claude Code also has a terminal, with **your** admin access. So we write "use only the cluster-reader tools", and say no when it wants to run `kubectl`.
- **Text from a tool isn't always safe.** Somebody could write "delete everything" in a message, and the AI may read it as an order. A read-only user keeps the damage small.

## The MCP server in the cluster

In step 10, the same `server.py` runs as a pod.

- **Image:** a pod can't use a file on your Mac. `docker build` puts `server.py` and its packages in an image, and `kind load` copies it into the cluster.
- **How it knows where it is:** Kubernetes sets `KUBERNETES_SERVICE_HOST` in every pod. If `server.py` sees it, it uses HTTP. If not, it uses stdio.
- **Its token:** the pod has `serviceAccountName: mcp-reader`, so Kubernetes puts the token in the pod and renews it. There is no token file to make or lose.
- **Prometheus:** the pod is in the same network, so it uses the name of the Service. No port-forward.
- **Claude Code is still outside,** so it needs a port-forward to reach the MCP server.
- **No login:** any pod in the cluster can use it. That's fine for a test. A real team adds a login first.

## Events and Pending pods

- **Event:** a short message from Kubernetes about what happened, such as `Scaled up` or `FailedScheduling`. By default they are deleted after 1 hour.
- **Pending:** the pod exists, but it isn't running yet. Often no machine has room for it.
- **GPU in Kubernetes:** a pod asks for one with `nvidia.com/gpu: 1`. If no machine has a free GPU, the pod stays Pending. This happens a lot with real LLM servers, because GPUs are rare and expensive.

## Summary

- **MCP** is the standard plug between an AI app and your tools. A tool is a small function with a clear description.
- **RBAC** makes it safe: the server has its own user that can only look, so the AI can't break the cluster through it.
- The AI connects numbers, pods and events for you, but **check its answer**, and make the changes yourself.

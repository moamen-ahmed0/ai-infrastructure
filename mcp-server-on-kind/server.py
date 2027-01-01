# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==2.4.1", "kubernetes==37.0.3", "requests==2.34.2"]
# ///
"""A small MCP server. It lets an AI assistant look at Prometheus and the cluster.

Every function with @tool is a tool. The AI reads the text under its name
to know what the tool does. There is no tool that changes anything.
"""
import functools
import os
import time
from pathlib import Path

import requests
import urllib3
from kubernetes import client, config
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import ToolAnnotations

NAMESPACE = "llm-app"
KUBECONFIG = str(Path(__file__).parent / "reader.kubeconfig")  # the read-only user

IN_CLUSTER = "KUBERNETES_SERVICE_HOST" in os.environ  # Kubernetes sets this in every pod
if IN_CLUSTER:
    PROMETHEUS = "http://monitoring-kube-prometheus-prometheus.monitoring:9090"
else:
    PROMETHEUS = "http://localhost:9090"  # the port-forward

server = MCPServer("cluster-reader")


def tool(function):
    """Make a function a tool. If it fails, say why in one line."""

    @functools.wraps(function)
    def safe(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except requests.RequestException:
            raise ToolError(f"Can't reach Prometheus at {PROMETHEUS}. On the Mac: is the port-forward running?")
        except (config.ConfigException, urllib3.exceptions.HTTPError):
            raise ToolError("Can't reach the cluster. Is it running, and is there a reader.kubeconfig?")
        except client.ApiException as error:
            raise ToolError(f"Kubernetes said no: {error.status} {error.reason}. 401 on the Mac = run scripts/make-kubeconfig.sh again")

    # read_only_hint tells the AI app that this tool only looks
    return server.tool(annotations=ToolAnnotations(read_only_hint=True))(safe)


def cluster():
    """Connect to Kubernetes as the read-only user."""
    if IN_CLUSTER:
        config.load_incluster_config()  # the token that Kubernetes gives to the pod
        return client.ApiClient()
    return config.new_client_from_config(KUBECONFIG)


@tool
def query_prometheus(query: str, minutes: int = 5) -> str:
    """Run a PromQL query and get the values of the last minutes, oldest first.

    Useful numbers of the LLM servers:
    - vllm:num_requests_waiting   requests waiting in line, for each pod
    - vllm:num_requests_running   requests being answered now, for each pod
    """
    minutes = max(1, min(minutes, 60))
    step = minutes * 5  # seconds between two values, so we get about 12 values
    now = time.time()
    answer = requests.get(
        f"{PROMETHEUS}/api/v1/query_range",
        params={"query": query, "start": now - minutes * 60, "end": now, "step": step},
        timeout=10,
    ).json()
    if answer["status"] != "success":
        return f"Prometheus error: {answer['error']}"

    lines = []
    for series in answer["data"]["result"][:20]:
        name = series["metric"].get("pod", "all")
        values = ", ".join(value for _, value in series["values"])
        lines.append(f"{name}: {values}")
    if not lines:
        return "No data for this query."
    return f"One value every {step} seconds, oldest first:\n" + "\n".join(lines)


@tool
def list_pods() -> str:
    """List the pods: are they running and ready? If not, why?"""
    lines = []
    for pod in client.CoreV1Api(cluster()).list_namespaced_pod(NAMESPACE).items:
        conditions = {c.type: c for c in pod.status.conditions or []}
        ready = conditions.get("Ready")
        line = f"{pod.metadata.name}: {pod.status.phase}, ready: {ready.status if ready else 'False'}"
        scheduled = conditions.get("PodScheduled")
        if scheduled and scheduled.status == "False":
            line += f", no machine found: {scheduled.message}"
        for container in pod.status.container_statuses or []:
            line += f", restarts: {container.restart_count}"
            if container.state.waiting:
                line += f", waiting: {container.state.waiting.reason}"
        lines.append(line)
    return "\n".join(lines) or "No pods."


@tool
def list_deployments() -> str:
    """List the deployments: pods wanted and ready, their settings, and the autoscalers."""
    api = cluster()
    lines = []
    for item in client.AppsV1Api(api).list_namespaced_deployment(NAMESPACE).items:
        lines.append(f"{item.metadata.name}: {item.spec.replicas} pods wanted, {item.status.ready_replicas or 0} ready")
        for container in item.spec.template.spec.containers:
            lines.append(f"  settings: {' '.join(container.args or [])}")
            lines.append(f"  limits of each pod: {container.resources.limits}")
    scalers = client.AutoscalingV2Api(api).list_namespaced_horizontal_pod_autoscaler(NAMESPACE).items
    for item in scalers:
        lines.append(f"autoscaler {item.metadata.name}: {item.spec.min_replicas} to {item.spec.max_replicas} pods")
    if not scalers:
        lines.append("autoscalers: none")
    return "\n".join(lines)


@tool
def list_events() -> str:
    """List the last 20 events: what Kubernetes did, and what went wrong. Newest first."""

    def when(event):
        return event.last_timestamp or event.event_time or event.metadata.creation_timestamp

    events = client.CoreV1Api(cluster()).list_namespaced_event(NAMESPACE).items
    events.sort(key=when, reverse=True)
    return "\n".join(
        f"{when(e):%H:%M:%S} {e.type} {e.reason}, {e.involved_object.name}: {e.message}" for e in events[:20]
    ) or "No events."


if __name__ == "__main__":
    if IN_CLUSTER:
        server.run("streamable-http", host="0.0.0.0", port=8000, stateless_http=True)  # over the network
    else:
        server.run()  # over stdin and stdout, the AI app starts it

# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==2.4.1", "kubernetes==37.0.3", "requests==2.34.2"]
# ///
"""A small MCP server. It lets an AI assistant look at Prometheus and the cluster.

Every function with @tool is a tool. The AI reads the text under its name
to know what the tool does. There is no tool that changes anything.
"""
# Get the tools we need (import = use code from a library)
import functools  # help to wrap a function in another one (decorator)
import os  # read the settings of the computer or the pod (environment variables)
import time  # what time is it now?
from pathlib import Path  # find files and folders (file paths)

import requests  # ask Prometheus (HTTP requests)
import urllib3  # only to know its errors, when the cluster doesn't answer
from kubernetes import client, config  # client = ask Kubernetes, config = log in
from mcp.server import MCPServer  # the MCP server itself
from mcp.server.mcpserver.exceptions import ToolError  # an error that the AI can read
from mcp_types import ToolAnnotations  # extra information about a tool

# Names that never change in this file (constants, written in CAPITALS)
NAMESPACE = "llm-app"
KUBECONFIG = str(Path(__file__).parent / "reader.kubeconfig")  # the read-only user

# Are we in a pod, or on the Mac? (True or False = a boolean)
IN_CLUSTER = "KUBERNETES_SERVICE_HOST" in os.environ  # Kubernetes sets this in every pod
# The address of Prometheus is different in the two places (if / else = a condition)
if IN_CLUSTER:
    PROMETHEUS = "http://monitoring-kube-prometheus-prometheus.monitoring:9090"
else:
    PROMETHEUS = "http://localhost:9090"  # the port-forward

# Make the MCP server. It has no tools yet: each @tool below adds one (object)
server = MCPServer("cluster-reader")


# Our helper for the tools (decorator = a function that adds something to another function)
def tool(function):
    """Make a function a tool. If it fails, say why in one line."""

    # Keep the name and the text of the real function, because the AI reads them
    @functools.wraps(function)
    # The same function, but with clear errors (*args, **kwargs = pass on everything we get)
    def safe(*args, **kwargs):
        # Try to run the tool. If it fails, go to the "except" that fits (error handling)
        try:
            return function(*args, **kwargs)
        # Prometheus doesn't answer (raise = stop here with this error)
        except requests.RequestException:
            raise ToolError(f"Can't reach Prometheus at {PROMETHEUS}. On the Mac: is the port-forward running?")
        # The cluster doesn't answer, or the kubeconfig file is missing
        except (config.ConfigException, urllib3.exceptions.HTTPError):
            raise ToolError("Can't reach the cluster. Is it running, and is there a reader.kubeconfig?")
        # Kubernetes answered, but refused: 401 = it doesn't accept the token, 403 = not allowed (RBAC)
        except client.ApiException as error:
            raise ToolError(f"Kubernetes said no: {error.status} {error.reason}. 401 on the Mac = run scripts/make-kubeconfig.sh again")

    # Give the function to the MCP server (register the tool)
    # read_only_hint tells the AI app that this tool only looks
    return server.tool(annotations=ToolAnnotations(read_only_hint=True))(safe)


# Log in to Kubernetes. The 3 "list" tools use it
def cluster():
    """Connect to Kubernetes as the read-only user."""
    if IN_CLUSTER:
        config.load_incluster_config()  # the token that Kubernetes gives to the pod
        return client.ApiClient()
    # On the Mac: use the token in reader.kubeconfig
    return config.new_client_from_config(KUBECONFIG)


# Tool 1: the numbers
# query: str = a text that the AI must send. minutes: int = 5 = a number, 5 if the AI sends nothing (type hints, default value)
# The text in """ is for the AI: it tells what the tool does (docstring)
@tool
def query_prometheus(query: str, minutes: int = 5) -> str:
    """Run a PromQL query and get the values of the last minutes, oldest first.

    Useful numbers of the LLM servers:
    - vllm:num_requests_waiting   requests waiting in line, for each pod
    - vllm:num_requests_running   requests being answered now, for each pod
    """
    # Never less than 1 minute or more than 60, even if the AI asks for it
    minutes = max(1, min(minutes, 60))
    step = minutes * 5  # seconds between two values, so we get about 12 values
    now = time.time()  # in seconds (Unix time)
    # Ask Prometheus, and wait at most 10 seconds (GET request, .json() = turn the answer into Python data)
    answer = requests.get(
        f"{PROMETHEUS}/api/v1/query_range",
        params={"query": query, "start": now - minutes * 60, "end": now, "step": step},
        timeout=10,
    ).json()
    # The query is wrong? Tell the AI, so it can try another one
    if answer["status"] != "success":
        return f"Prometheus error: {answer['error']}"

    # Write one line for each pod, 20 at most ([] = an empty list, for = a loop, [:20] = the first 20)
    lines = []
    for series in answer["data"]["result"][:20]:
        # The name of the pod, or "all" if there is none
        name = series["metric"].get("pod", "all")
        # Prometheus sends pairs: time and value. Keep only the value (_ = we don't need this one)
        values = ", ".join(value for _, value in series["values"])
        # Add the line to the list (f"..." = f-string, a text with values inside)
        lines.append(f"{name}: {values}")
    if not lines:
        return "No data for this query."
    # Make one text from all the lines ("\n" = a new line)
    return f"One value every {step} seconds, oldest first:\n" + "\n".join(lines)


# Tool 2: the pods
@tool
def list_pods() -> str:
    """List the pods: are they running and ready? If not, why?"""
    lines = []
    # Ask Kubernetes for all the pods, and look at them one by one (API call)
    for pod in client.CoreV1Api(cluster()).list_namespaced_pod(NAMESPACE).items:
        # The checks of this pod, by name: "Ready", "PodScheduled", ... (dictionary = name: value)
        # "or []" = use an empty list if there is nothing yet
        conditions = {c.type: c for c in pod.status.conditions or []}
        ready = conditions.get("Ready")
        # Start the line: name, Running or Pending, ready or not
        line = f"{pod.metadata.name}: {pod.status.phase}, ready: {ready.status if ready else 'False'}"
        # No machine for this pod? Add the reason, such as "Insufficient nvidia.com/gpu"
        scheduled = conditions.get("PodScheduled")
        if scheduled and scheduled.status == "False":
            line += f", no machine found: {scheduled.message}"
        # Add how often it restarted, and what it's waiting for (+= = add to the end of the text)
        for container in pod.status.container_statuses or []:
            line += f", restarts: {container.restart_count}"
            if container.state.waiting:
                line += f", waiting: {container.state.waiting.reason}"
        lines.append(line)
    # No lines? Then say "No pods."
    return "\n".join(lines) or "No pods."


# Tool 3: the deployments and the autoscalers
@tool
def list_deployments() -> str:
    """List the deployments: pods wanted and ready, their settings, and the autoscalers."""
    api = cluster()  # log in once, and use it for both questions
    lines = []
    # First the deployments: how many pods do we want, and how many are ready?
    for item in client.AppsV1Api(api).list_namespaced_deployment(NAMESPACE).items:
        lines.append(f"{item.metadata.name}: {item.spec.replicas} pods wanted, {item.status.ready_replicas or 0} ready")
        # The settings show "4 at a time", and the limits show if it asks for a GPU
        for container in item.spec.template.spec.containers:
            lines.append(f"  settings: {' '.join(container.args or [])}")
            lines.append(f"  limits of each pod: {container.resources.limits}")
    # Then the autoscalers: does anything add pods? (HPA)
    scalers = client.AutoscalingV2Api(api).list_namespaced_horizontal_pod_autoscaler(NAMESPACE).items
    for item in scalers:
        lines.append(f"autoscaler {item.metadata.name}: {item.spec.min_replicas} to {item.spec.max_replicas} pods")
    # Say it clearly if there are none, so the AI doesn't have to guess
    if not scalers:
        lines.append("autoscalers: none")
    return "\n".join(lines)


# Tool 4: what happened in the cluster
@tool
def list_events() -> str:
    """List the last 20 events: what Kubernetes did, and what went wrong. Newest first."""

    # When did it happen? Events save the time in different places, so take the first one that is there
    def when(event):
        return event.last_timestamp or event.event_time or event.metadata.creation_timestamp

    events = client.CoreV1Api(cluster()).list_namespaced_event(NAMESPACE).items
    # Put the newest first (key=when = sort by this time, reverse = from new to old)
    events.sort(key=when, reverse=True)
    # One line for each of the newest 20: time, type, reason, which object, message (%H:%M:%S = hours, minutes, seconds)
    return "\n".join(
        f"{when(e):%H:%M:%S} {e.type} {e.reason}, {e.involved_object.name}: {e.message}" for e in events[:20]
    ) or "No events."


# Start the server, but only if we run this file directly, not if another file imports it
if __name__ == "__main__":
    # Choose how to talk to the AI app (MCP transport: Streamable HTTP or stdio)
    if IN_CLUSTER:
        # 0.0.0.0 = accept requests from outside the pod. stateless = every request stands alone
        server.run("streamable-http", host="0.0.0.0", port=8000, stateless_http=True)  # over the network
    else:
        server.run()  # over stdin and stdout, the AI app starts it

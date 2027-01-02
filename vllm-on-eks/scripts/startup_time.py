# /// script
# requires-python = ">=3.11"
# ///
"""How long did the newest model server need to start, and for what?

uv run scripts/startup_time.py step5-first-start
"""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

if len(sys.argv) != 2:
    sys.exit("Usage: uv run scripts/startup_time.py <name>")
name = sys.argv[1]

# Ask Kubernetes for the pods, as JSON (subprocess = run another program)
command = ["kubectl", "get", "pods", "-n", "vllm", "-l", "app=model-server", "-o", "json"]
pods = json.loads(subprocess.run(command, capture_output=True, text=True, check=True).stdout)["items"]
if not pods:
    sys.exit("There is no model server. Did you run step 5?")

# Take the pod that was made last (max with a key)
pod = max(pods, key=lambda p: p["metadata"]["creationTimestamp"])

# Find the time of each moment. Kubernetes writes them in the status of the pod
conditions = {c["type"]: c for c in pod["status"].get("conditions", [])}
if conditions.get("Ready", {}).get("status") != "True":
    sys.exit(f"{pod['metadata']['name']} isn't ready yet. Wait, and try again.")
container = pod["status"]["containerStatuses"][0]
moments = [
    pod["metadata"]["creationTimestamp"],  # we asked for the pod
    conditions["PodScheduled"]["lastTransitionTime"],  # it got a machine with a GPU
    container["state"]["running"]["startedAt"],  # the image is there, vLLM starts
    conditions["Ready"]["lastTransitionTime"],  # the model is loaded, it can answer
]
created, scheduled, started, ready = [datetime.fromisoformat(moment) for moment in moments]


def seconds(begin, end):
    """The time between two moments, in seconds."""
    return f"{(end - begin).total_seconds():.0f} s"


lines = [
    f"test: {name}",
    f"wait for a machine: {seconds(created, scheduled)}",
    f"get the image: {seconds(scheduled, started)}",
    f"load the model: {seconds(started, ready)}",
    f"total: {seconds(created, ready)}",
]
if container["restartCount"]:
    lines.append(f"careful: vLLM restarted {container['restartCount']} times, so these times are not right")

# Show the result, and save it in results/
text = "\n".join(lines)
print(text)
folder = Path(__file__).parent.parent / "results"
folder.mkdir(exist_ok=True)
file = folder / f"{name}-{datetime.now():%H%M%S}.txt"
file.write_text(text + "\n")
print(f"saved results/{file.name}")

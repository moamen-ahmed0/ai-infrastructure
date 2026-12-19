"""Load test: fake users chatting through the router.

- 10 users chat at the same time, 5 questions each.
- Like a real chat app, every message sends the whole conversation so far.
- Each chat starts with its own ID, so its notes (KV cache) are unique.
- Saves one row per request to results/ and prints a summary.
- File name says which test it was: step3-round-robin-ram-on-153012.csv
  = step 3, round-robin router, servers' RAM cache on, run at 15:30:12.

Run:  uv run loadtest/loadtest.py
      uv run loadtest/loadtest.py my-name    (to pick the file name yourself)
"""

import csv
import json
import re
import statistics
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROUTER = "http://127.0.0.1:8080/v1/chat/completions"
SERVERS = ["http://127.0.0.1:8081", "http://127.0.0.1:8082", "http://127.0.0.1:8083"]
USERS = 10
QUESTIONS = [
    "What is a pod?",
    "What is a node?",
    "What does the scheduler do?",
    "What is a Service?",
    "What is a Deployment?",
]

STEP = {"round-robin": 3, "cache-aware": 4, "load-aware": 5}  # which step uses which router mode

ROOT = Path(__file__).resolve().parent.parent
LONG_TEXT = (ROOT / "prompts" / "long.txt").read_text()
RUN_ID = time.strftime("%H%M%S")  # new IDs every run, so old notes never help


def ram_cache():
    """Is the servers' RAM cache on or off?

    The servers don't report it, so read how they were started:
    "--cache-ram 0" (or "-cram 0") means off. Otherwise it's on (the default).
    """
    running = subprocess.run(["ps", "-axo", "args="], capture_output=True, text=True).stdout
    servers = [line for line in running.splitlines() if line.split() and line.split()[0].endswith("llama-server")]
    off = [line for line in servers if re.search(r"(--cache-ram|-cram)[ =]0\b", line)]
    if not off:
        return "on"
    return "off" if len(off) == len(servers) else "mixed"


RAM_CACHE = ram_cache()


def post(url, payload, chat_id="-"):
    """Send JSON, return (answer as dict, response headers, time in ms)."""
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "X-Chat-ID": chat_id},
    )
    start = time.perf_counter()
    with urllib.request.urlopen(request) as response:
        answer = json.load(response)
        headers = response.headers
    return answer, headers, (time.perf_counter() - start) * 1000


def chat(user):
    """One user: 5 questions, each sent with the whole conversation so far."""
    chat_id = f"{RUN_ID}-{user}"
    messages = []
    rows = []
    for turn, question in enumerate(QUESTIONS, start=1):
        if turn == 1:
            # First message: unique ID + the long text + the question
            question = f"Chat ID: {chat_id}\n\n{LONG_TEXT}\nQuestion: {question}"
        messages.append({"role": "user", "content": question})

        answer, headers, wall_ms = post(
            ROUTER, {"messages": messages, "max_tokens": 64, "temperature": 0}, chat_id
        )
        messages.append({"role": "assistant", "content": answer["choices"][0]["message"]["content"]})

        t = answer["timings"]
        rows.append({
            "router": headers.get("X-Router-Mode", "unknown"),  # how the server was chosen
            "ram_cache": RAM_CACHE,  # servers' RAM cache: on or off
            "user": user,
            "turn": turn,
            "server": headers.get("X-Server", "?").rsplit(":", 1)[-1],  # just the port
            "cache_n": t["cache_n"],  # tokens reused from the notes
            "prompt_n": t["prompt_n"],  # tokens it had to read
            "prompt_ms": round(t["prompt_ms"], 1),  # reading time = TTFT
            "tpot_ms": round(t["predicted_per_token_ms"], 2),  # time per output token
            "wall_ms": round(wall_ms),  # total time seen by the user, waiting in line included
        })
    return rows


def summary(rows):
    """Print one line per turn, then totals."""
    print(f"\n{'turn':>4} {'cache_n':>8} {'prompt_n':>9} {'TTFT ms':>8}   (averages)")
    for turn in range(1, len(QUESTIONS) + 1):
        r = [row for row in rows if row["turn"] == turn]
        print(
            f"{turn:>4} {statistics.mean(x['cache_n'] for x in r):>8.0f}"
            f" {statistics.mean(x['prompt_n'] for x in r):>9.0f}"
            f" {statistics.mean(x['prompt_ms'] for x in r):>8.0f}"
        )

    follow_ups = [row for row in rows if row["turn"] > 1]  # turn 1 is always new
    reused = sum(r["cache_n"] for r in follow_ups)
    read = sum(r["prompt_n"] for r in follow_ups)
    ttft = sorted(r["prompt_ms"] for r in follow_ups)
    print("\nFollow-up messages (turns 2-5):")
    print(f"  avg TTFT:        {statistics.mean(ttft):.0f} ms")
    print(f"  p95 TTFT:        {ttft[int(len(ttft) * 0.95) - 1]:.0f} ms")
    print(f"  tokens read:     {read}")
    print(f"  cache reuse:     {reused / (reused + read):.0%}")


if __name__ == "__main__":
    # Warm-up: the first request after a server starts is always slower
    print("warm-up:", end=" ", flush=True)
    for server in SERVERS:
        post(server + "/v1/chat/completions", {"messages": [{"role": "user", "content": "Hi"}], "max_tokens": 8})
        print(server.rsplit(":", 1)[-1], end=" ", flush=True)
    print("done")

    print(f"servers' RAM cache: {RAM_CACHE}")
    print(f"{USERS} users x {len(QUESTIONS)} questions through the router...")
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=USERS) as pool:
        rows = [row for user_rows in pool.map(chat, range(1, USERS + 1)) for row in user_rows]
    print(f"done in {time.perf_counter() - start:.0f} s")

    # File name: your own name if given, else e.g. step3-round-robin-ram-on-153012
    mode = rows[0]["router"]
    default = f"step{STEP.get(mode, 0)}-{mode}-ram-{RAM_CACHE}-{RUN_ID}"
    name = sys.argv[1] if len(sys.argv) > 1 else default
    out = ROOT / "results" / f"{name}.csv"
    with out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"saved {out.relative_to(ROOT)}")

    summary(rows)

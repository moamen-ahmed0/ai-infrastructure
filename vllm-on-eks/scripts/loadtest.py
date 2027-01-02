"""Load test: 20 users ask the model server questions for 90 seconds.

It's the same test as in llm-autoscaling-on-kind, so we can compare the numbers.
scripts/load.sh runs this file in a pod inside the cluster.
"""
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

# The settings of the test (constants)
URL = "http://model-server:8000/v1/chat/completions"
USERS = 20
SECONDS = 90

# The question that every user sends (a dictionary, sent as JSON)
QUESTION = {
    "model": "Qwen/Qwen3-1.7B",
    "messages": [{"role": "user", "content": "What is a pod?"}],
    "max_tokens": 150,
    "ignore_eos": True,  # always write 150 tokens, so every answer is the same size
    "stream": True,  # send the answer word by word, so we can time the first word
    "stream_options": {"include_usage": True},  # at the end, say how many tokens it wrote
}


def ask():
    """Ask one question. Give back: time to the first word, total time, tokens written."""
    request = urllib.request.Request(URL, json.dumps(QUESTION).encode(), {"Content-Type": "application/json"})
    start = time.time()
    first = None
    tokens = 0

    # Read the answer while it arrives, one line at a time (streaming)
    with urllib.request.urlopen(request, timeout=300) as response:
        for line in response:
            if not line.startswith(b"data: {"):
                continue  # skip the empty lines and the last "[DONE]" line
            piece = json.loads(line[6:])

            # Is this the first piece with text? Then save the time (TTFT)
            if first is None and piece["choices"] and piece["choices"][0]["delta"].get("content"):
                first = time.time() - start

            # The last piece has the number of tokens (usage)
            if piece.get("usage"):
                tokens = piece["usage"]["completion_tokens"]

    if first is None:
        raise ValueError("the answer was empty")
    return first, time.time() - start, tokens


def user(end):
    """One user: ask, wait for the answer, ask again, until the time is over (while = a loop)."""
    answers = []
    failed = 0
    while time.time() < end:
        try:
            answers.append(ask())
        except (OSError, ValueError) as error:  # the server said no, or didn't answer
            failed += 1
            print("failed:", error, file=sys.stderr)
            time.sleep(1)
    return answers, failed


# Start all the users at the same time (threads) and wait for them
start = time.time()
with ThreadPoolExecutor(USERS) as pool:
    results = list(pool.map(user, [start + SECONDS] * USERS))
duration = time.time() - start

# Put the answers of all the users in one list
answers = [answer for user_answers, _ in results for answer in user_answers]
failed = sum(user_failed for _, user_failed in results)

print("test:", sys.argv[1])
print(f"questions answered: {len(answers)} (failed: {failed})")
if answers:
    # Split the list into three: first words, total times, tokens (zip)
    firsts, totals, tokens = zip(*answers)
    print(f"average time to first word: {sum(firsts) / len(firsts):.1f} s")
    print(f"average answer time: {sum(totals) / len(totals):.1f} s")
    print(f"slowest answer: {max(totals):.1f} s")
    print(f"tokens per second, all users together: {sum(tokens) / duration:.0f}")
    # After the first word: how fast does one user see the next words?
    speeds = [(count - 1) / (total - first) for first, total, count in answers if total > first]
    print(f"tokens per second, for one user: {sum(speeds) / len(speeds):.0f}")

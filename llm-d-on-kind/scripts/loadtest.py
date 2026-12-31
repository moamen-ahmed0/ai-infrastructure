"""Load test: 10 users chatting at the same time, 5 questions each.

Runs in a temporary pod inside the cluster. Start it with scripts/loadtest.sh.
Like a real chat app, every message sends the whole conversation so far.
With --heavy, user 1 sends one very long question instead, and the other
9 users start one by one while a pod is still reading it.
"""

import json
import os
import statistics
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = os.environ["URL"] + "/v1/chat/completions"
MODEL = os.environ["MODEL"]
USERS = 10
QUESTIONS = [
    "What is a pod?",
    "What is a node?",
    "What does the scheduler do?",
    "What is a Service?",
    "What is a Deployment?",
]
LONG_TEXT = "The llm-d router keeps a conversation on the server that already caches its prefix. " * 100  # ~1,700 tokens
HEAVY = os.environ.get("HEAVY") == "yes"
RUN_ID = time.strftime("%H%M%S")  # new IDs every run, so old caches never help
START = time.perf_counter()


def ask(messages):
    """Send one message. Return the answer and its numbers."""
    body = {"model": MODEL, "messages": messages, "max_tokens": 64,
            "stream": True, "stream_options": {"include_usage": True}}
    request = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    answer, ttft, usage = "", None, None
    start = time.perf_counter()
    with urllib.request.urlopen(request, timeout=60) as response:
        pod = response.headers["x-inference-pod"]  # which pod answered
        for line in response:
            if not line.startswith(b"data: {"):
                continue
            chunk = json.loads(line[6:])
            usage = chunk["usage"] or usage  # the last chunk has the token counts
            for choice in chunk["choices"]:
                text = choice["delta"].get("content", "")
                if text and ttft is None:
                    ttft = (time.perf_counter() - start) * 1000  # time to first token
                answer += text
    total = (time.perf_counter() - start) * 1000
    return answer, pod, usage["prompt_tokens"], usage["prompt_tokens_details"]["cached_tokens"], ttft, total


def chat(user):
    """One user: 5 questions, one after the other."""
    heavy = HEAVY and user == 1  # one question of ~29,000 tokens
    if HEAVY and not heavy:
        time.sleep(0.3 + 0.12 * (user - 2))  # start one by one, after the long question
    messages, rows = [], []
    for turn, question in enumerate(QUESTIONS[:1] if heavy else QUESTIONS, start=1):
        if turn == 1:  # a unique ID first, so each chat has its own cache
            question = f"Chat ID: {RUN_ID}-{user}. {LONG_TEXT * (17 if heavy else 1)} Question: {question}"
        messages.append({"role": "user", "content": question})
        sent = (time.perf_counter() - START) * 1000  # when this message was sent
        answer, pod, prompt, cached, ttft, total = ask(messages)
        messages.append({"role": "assistant", "content": answer})
        rows.append((user, turn, pod, prompt, cached, round(ttft or total), round(total), round(sent)))
    return rows


with ThreadPoolExecutor(max_workers=USERS) as pool:
    rows = [row for user_rows in pool.map(chat, range(1, USERS + 1)) for row in user_rows]

# loadtest.sh saves the lines that start with "csv:"
print("csv:user,turn,pod,prompt_tokens,cached_tokens,ttft_ms,total_ms,sent_ms")
for row in rows:
    print("csv:" + ",".join(map(str, row)))

follow_ups = [row for row in rows if row[1] > 1]  # question 1 is always new
prompt = sum(row[3] for row in follow_ups)
cached = sum(row[4] for row in follow_ups)
ttft = sorted(row[5] for row in follow_ups)
chats = range(2 if HEAVY else 1, USERS + 1)  # the very long question isn't a chat
stayed = sum(len({row[2] for row in rows if row[0] == user}) == 1 for user in chats)
pods = [row[2] for row in rows]

print(f"requests per pod:           {' / '.join(str(pods.count(pod)) for pod in sorted(set(pods)))}")
print(f"chats that stayed on 1 pod: {stayed} of {len(chats)}")
if HEAVY:
    busy_pod, reading_until = rows[0][2], rows[0][7] + rows[0][5]  # rows[0] = the long question
    during = [row[2] for row in rows[1:] if row[7] < reading_until]
    print(f"very long question:         {rows[0][3]} tokens, its pod was busy reading for {rows[0][5]} ms")
    print(f"messages sent meanwhile:    {len(during)}, to the busy pod: {during.count(busy_pod)}")
print("follow-up questions (2 to 5):")
print(f"  found in cache:           {cached / prompt:.0%}")
print(f"  tokens read from scratch: {prompt - cached}")
print(f"  time to first token:      average {statistics.mean(ttft):.0f} ms, p95 {ttft[int(len(ttft) * 0.95) - 1]} ms")

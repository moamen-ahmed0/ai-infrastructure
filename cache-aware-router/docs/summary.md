# Summary

## What we built

A small router in front of 3 llama.cpp servers, and a load test where 10 users chat at the same time. We tried 3 ways to pick a server.

| Router | How it picks | Result |
| --- | --- | --- |
| **Round-robin** | The next server in turn | Chats jump between servers and get re-read: 27,087 tokens read, 64% cache reuse (by luck) |
| **Cache-aware** | Each chat goes back to its server | 630 tokens read (43× less work), 99% reuse, first token 8× faster |
| **Load-aware** | Cache-aware, plus new chats go to the least busy server, and a chat moves if its server is too busy | One very long request no longer blocks others: slowest wait 21.1 s → 6.5 s |

Numbers: [results.md](results.md)

## What we learned

1. **Every request has two parts:** reading the prompt (prefill, sets TTFT) and writing the answer (decode, sets TPOT).
2. **The KV cache skips the reading part,** but it lives on **one** server only.
3. **Round-robin throws the cache away.** A server's memory can hide some of the waste, but only by luck.
4. **Cache alone isn't enough.** If one server is busy with a long request, the chats stuck on it wait in line.
5. **Server numbers can look perfect while users wait.** TTFT was 51 ms while 2 users waited 20 seconds.

## Best practices

### Routing

- **Don't use plain round-robin for chat traffic.** It's fine for normal web apps, not for LLMs.
- **Send each request to the server that already has its notes (KV cache).**
- **Also check load:** send new chats to the least busy server, and move a chat when waiting would cost more than reading it again.
- **Use real load numbers from the servers** (requests waiting in line, KV cache memory used). Our router only guessed load from `max_tokens`.
- **Watch out for very long requests:** limit `max_tokens`, or give them their own servers.

### Measuring

- **Measure what users wait** (response time, waiting in line included), not only the server's TTFT.
- **Look at the slowest requests** (max, p99), not only the average and p95. Here p95 missed the 2 stuck users.
- **Count work, not only time.** Tokens read and cache reuse are exact; times change from run to run.
- **Warm up the servers** before measuring.
- **Make tests repeatable:** `temperature: 0`, new chat IDs every run, the same test run more than once, and compare runs done close together.

### Servers

- **Give each server enough memory for many chats' notes.** With room for only one chat (RAM cache off), cache reuse was 0%.
- **One GPU per server.** Our 3 servers shared one Mac GPU, which made them slower when they worked at the same time.

## How LLM-D does it

LLM-D runs the same idea on Kubernetes, for many GPUs.

| Our project | LLM-D |
| --- | --- |
| `router.py`: one address | **Gateway** (Kubernetes Gateway API) with an **inference scheduler** that picks the pod |
| Chat ID → server (cache-aware) | **Prefix-cache-aware scoring:** checks which pod already has the beginning of the prompt cached. No chat ID needed, and it also works when users share the same beginning (like a system prompt). |
| Load = tokens still to write (a guess) | **Load-aware scoring** from each pod's real metrics: requests waiting in line, KV cache memory used |
| `if` rules (`TOO_BUSY = 512`) | **Weighted scores:** each pod gets a score for cache and one for load, and the best total wins |
| llama-server on a Mac | **vLLM** pods on GPUs, managed by Kubernetes |
| Every server does both prefill and decode | Can **split prefill and decode** into separate pods |
| Small model, one GPU | Large models can be **sharded** across GPUs (LeaderWorkerSet) |

**In one line:** our router is a small version of LLM-D's scheduler. Pick the server by **cache + load**, and measure what users really wait.

## Next

Try the same idea on Kubernetes: kind + llm-d's vLLM simulator + the Gateway API Inference Extension. No GPU is needed.

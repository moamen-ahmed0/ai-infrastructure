# Cache-Aware LLM Router

Show why round-robin load balancing is bad for LLMs, then build a router that fixes it.

## The problem

Round-robin sends each request to the next server in turn. In a chat, the server that handled the last message keeps its work in memory (the **KV cache**). If the next message goes to another server, that server has to read the whole conversation again, so the reply is slower.

## The fix

A router that sends each conversation back to the server that already has its cache, and to a less busy server when that one is full.

## Docs

- [Steps](docs/steps.md): setup and how to run each step
- [Diagrams](docs/diagrams.md): how the project works, in pictures
- [New knowledge](docs/knowledge.md): new tools and ideas (llama.cpp)
- [Results](docs/results.md): full results of every test
- [Summary](docs/summary.md): what we learned, best practices, how LLM-D does it

## Folders

```
docs/       steps, diagrams, new knowledge, results, summary
router/     the router (round-robin, cache-aware, load-aware)
loadtest/   fake users sending chats
scripts/    helper scripts (ask.sh sends one prompt)
prompts/    test prompts
results/    test output
```

## Results

Follow-up messages (turns 2–5), 10 users × 5 questions:

| | Round-robin, RAM cache off | Round-robin, RAM cache on | Cache-aware, RAM cache on |
| --- | --- | --- | --- |
| Avg TTFT | 1,122 ms | 487 ms | **59 ms** |
| p95 TTFT | 1,585 ms | 1,572 ms | **61 ms** |
| Tokens read | 74,934 | 27,087 | **630** |
| Cache reuse | 0% | 64% | **99%** |

With one very long request (step 5), what users wait:

| | Cache-aware | Load-aware |
| --- | --- | --- |
| Slowest wait | 21.1 s | **6.5 s** |
| p95 wait | 4.9 s | 4.9 s |
| Cache reuse | 99% | 99% |

**In short:**
- **Round-robin** makes servers re-read chats. The RAM cache saves some work, but only by luck.
- **Cache-aware** sends each chat back to its server: 43× less work and an 8× faster first token than round-robin, every time.
- **Load-aware** also keeps one very long request from blocking other users: the slowest wait dropped from 21 s to 6.5 s.

## Best practices

- **Route by cache and load:** send each request to the server that has its notes, unless that server is too busy.
- **Use real server metrics** for load (requests waiting, KV cache memory), not guesses.
- **Measure what users wait,** including the slowest requests, not only server TTFT.
- **Count work** (tokens read, cache reuse); times change from run to run.

This is what LLM-D's scheduler does on Kubernetes: it scores each pod for cache and load, and the best total wins.

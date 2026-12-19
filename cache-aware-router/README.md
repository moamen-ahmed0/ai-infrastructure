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

## Folders

```
docs/       steps, diagrams, new knowledge
router/     the router (round-robin, cache-aware, load-aware)
loadtest/   fake users sending chats
scripts/    helper scripts (ask.sh sends one prompt)
prompts/    test prompts
results/    test output
```

## Results

Round-robin, follow-up messages (turns 2–5), 10 users × 5 questions:

| | RAM cache on | RAM cache off | Difference |
| --- | --- | --- | --- |
| Avg TTFT | 487 ms | 1,122 ms | 2.3× slower without RAM |
| p95 TTFT | 1,572 ms | 1,585 ms | About the same |
| Tokens read | 27,087 | 74,934 | 2.8× more work without RAM |
| Cache reuse | 64% | 0% | |

**In short:** without the RAM cache, every follow-up re-reads the whole chat. With it, servers reuse old notes when a chat comes back to them, but only by luck. The slowest requests (p95) are the same either way.

Full results with turn-by-turn tables: [docs/results.md](docs/results.md)

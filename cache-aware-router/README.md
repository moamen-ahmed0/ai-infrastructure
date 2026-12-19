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

| | Round-robin | Cache-aware | Cache + load-aware |
| --- | --- | --- | --- |
| Avg time to first token (ms) | | | |
| Tokens processed | | | |

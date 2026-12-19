# Cache-Aware LLM Router

Show why round-robin load balancing is bad for LLMs, then build a router that fixes it.

## The problem

Round-robin sends each request to the next server in turn. In a chat, the server that handled the last message keeps its work in memory (the **KV cache**). If the next message goes to another server, that server has to read the whole conversation again, so the reply is slower.

## The fix

A router that sends each conversation back to the server that already has its cache, and to a less busy server when that one is full.

## Diagrams

How the project works, in pictures: [docs/diagrams.md](docs/diagrams.md)

## New knowledge

New tools and ideas in this project (llama.cpp): [docs/knowledge.md](docs/knowledge.md)

## Folders

```
docs/       steps, new knowledge, diagrams
router/     the router (round-robin, cache-aware, load-aware)
loadtest/   fake users sending chats
scripts/    start / stop the 3 model servers
prompts/    test prompts
results/    test output
```

## Run

Runs directly on the Mac, not in Docker, so the model can use the Mac's GPU.

```bash
brew install llama.cpp
llama-server -hf ggml-org/gemma-3-1b-it-GGUF --port 8081 --parallel 1 -c 8192
```

## Steps

Details for each step: [docs/steps.md](docs/steps.md)

- [ ] 1. Measure a short vs a long prompt on one server
- [ ] 2. Send the same prompt twice and see the cache make it faster
- [ ] 3. Run 3 servers behind round-robin
- [ ] 4. Make the router cache-aware
- [ ] 5. Make it load-aware
- [ ] 6. Compare the results

## Results

| | Round-robin | Cache-aware | Cache + load-aware |
| --- | --- | --- | --- |
| Avg time to first token (ms) | | | |
| Tokens processed | | | |

# Steps

## Setup

Run everything from the `cache-aware-router` folder.

```bash
brew install llama.cpp

# Start the server (keep this terminal open)
llama-server -hf ggml-org/gemma-3-1b-it-GGUF --port 8081 --parallel 1 -c 8192
```

In a second terminal, use `scripts/ask.sh` to send prompts. It prints the speed numbers.

After every server start, send one warm-up and ignore it. The first request is always slower.

```bash
scripts/ask.sh "Hi" > /dev/null
```

## 1. Short vs long prompt

**Purpose:** learn the two parts of every request: reading the prompt (prefill) and writing the answer (decode).

```bash
scripts/ask.sh "What is Kubernetes?"
scripts/ask.sh --long
```

**You should see:**

| Part | Field | Meaning | Short vs long |
| --- | --- | --- | --- |
| **Cache** | `cache_n` | Tokens reused from the notes (KV cache), so not read again | About 0 for both |
| **Prefill** (reading the prompt) | `prompt_n` | Tokens it had to read | About 5 vs 1,740 |
| | `prompt_ms` | Reading time = **TTFT** (time to first token) | Much bigger for long |
| | `prompt_per_token_ms` | Reading time per token | Smaller for long (it reads in parallel) |
| | `prompt_per_second` | Reading speed | Much higher for long |
| **Decode** (writing the answer, one token at a time) | `predicted_n` | Tokens written (max = `n_predict`, 64) | Up to 64 |
| | `predicted_ms` | Total writing time | Depends on how many tokens it wrote |
| | `predicted_per_token_ms` | Time per written token = **TPOT** (time per output token) | About the same |
| | `predicted_per_second` | Writing speed = **throughput** (tokens per second) | About the same |

**Core formulas:**

- **Total wait for an answer ≈ TTFT + tokens written × TPOT**
- **Prompt size = `cache_n` + `prompt_n`.** Only `prompt_n` costs reading time; cached tokens are free.

## 2. See the cache

**Purpose:** see that the server remembers work it already did (the KV cache). This memory is what round-robin throws away.

Restart the server and warm it up, so its notes are empty. Sending another prompt is not enough: the server also keeps old notes in RAM. Then:

```bash
scripts/ask.sh --long "What is a pod?"    # A
scripts/ask.sh --long "What is a node?"   # B
```

**You should see:** B has a big `cache_n`, a tiny `prompt_n` and a tiny `prompt_ms`. It reads only the new question.

## 3. Round-robin

**Purpose:** see the problem with round-robin.

Start 3 servers:

```bash
for port in 8081 8082 8083; do
  llama-server -hf ggml-org/gemma-3-1b-it-GGUF --port $port --parallel 1 -c 8192 &
done
```

Write:
- `router/router.py`: sends each request to the next server in turn.
- `loadtest/loadtest.py`: 10 users, 5 messages each, all starting with the long prompt. Saves the timings of every request to `results/`.

**You should see:** follow-up messages have a small `cache_n` and a big `prompt_ms`.

## 4. Cache-aware

**Purpose:** fix the problem.

Change the router to send each chat back to the server that handled it before. Run the load test again.

**You should see:** follow-up messages have a big `cache_n` and a small `prompt_ms`.

## 5. Load-aware

**Purpose:** don't let one server get too busy while others sit idle.

If the chat's server is busy, send the request to the least busy one. Test with one very long request mixed with many short ones.

**You should see:** short requests don't wait behind the long one.

## 6. Compare

**Purpose:** prove with numbers which router is best.

Fill in the results table in [README.md](../README.md), then stop the servers:

```bash
pkill llama-server
```

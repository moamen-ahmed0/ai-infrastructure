# Steps

## 1. Short vs long prompt

**Purpose:** learn the two parts of every LLM request: reading the prompt (prefill) and writing the answer (decode). Long prompts make the first word slow.

Start one server:

```bash
llama-server -hf ggml-org/gemma-3-1b-it-GGUF --port 8081 --parallel 1 -c 8192
```

Send a short prompt:

```bash
curl -s localhost:8081/completion \
  -d '{"prompt": "What is Kubernetes?", "n_predict": 64}' | jq .timings
```

Put about 1,500 words of text in `prompts/long.txt`, then send it:

```bash
jq -n --rawfile p prompts/long.txt '{prompt: $p, n_predict: 64}' \
  | curl -s localhost:8081/completion -d @- | jq .timings
```

Look at:
- `prompt_ms`: time to read the prompt (time to first token)
- `predicted_per_token_ms`: time per output token

**You should see:** the long prompt takes much longer to read, but output tokens come at about the same speed.

## 2. See the cache

**Purpose:** see that the server remembers work it already did (the KV cache), so a repeated prompt is almost free. This memory is what round-robin throws away.

Send the long prompt with question A, then again with question B:

```bash
jq -n --rawfile p prompts/long.txt '{prompt: ($p + "\nQuestion: What is a pod?"), n_predict: 64}' \
  | curl -s localhost:8081/completion -d @- | jq .timings

jq -n --rawfile p prompts/long.txt '{prompt: ($p + "\nQuestion: What is a node?"), n_predict: 64}' \
  | curl -s localhost:8081/completion -d @- | jq .timings
```

Look at `prompt_n` (tokens it had to read) and `prompt_ms`.

**You should see:** the second request reads only the new question, so it's much faster.

## 3. Round-robin

**Purpose:** see the problem. When a chat moves to another server, its cache is lost and the whole conversation is read again.

Start 3 servers:

```bash
llama-server -hf ggml-org/gemma-3-1b-it-GGUF --port 8081 --parallel 1 -c 8192 &
llama-server -hf ggml-org/gemma-3-1b-it-GGUF --port 8082 --parallel 1 -c 8192 &
llama-server -hf ggml-org/gemma-3-1b-it-GGUF --port 8083 --parallel 1 -c 8192 &
```

Then:
- Write `router/router.py`: sends each request to the next server in turn.
- Write `loadtest/loadtest.py`: 10 users, each chatting 5 times, all starting with the same long prompt. Save the time to first token and `prompt_n` for each request in `results/`.

**You should see:** follow-up messages go to servers without the chat's cache, so they're slow.

## 4. Cache-aware

**Purpose:** fix the problem by keeping each chat on the server that has its cache.

Change the router to send each chat to the server that handled it before. Run the load test again.

**You should see:** fewer tokens read again, and faster replies.

## 5. Load-aware

**Purpose:** fix the new problem the fix creates: one server can get too busy while others sit idle. A good router balances cache and load, like LLM-D does.

Count how many requests each server is busy with. If the chat's server is too busy, send the request to the least busy one. Test with one very long request mixed with many short ones.

**You should see:** with round-robin, short requests wait behind the long one. The load-aware router sends them to a free server.

## 6. Compare

**Purpose:** prove with real numbers which router is best.

Fill in the results table in [README.md](../README.md).

Stop the servers:

```bash
pkill llama-server
```

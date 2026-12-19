# Steps

Run everything from the `cache-aware-router` folder.

## Setup

```bash
brew install llama.cpp
llama-server -hf ggml-org/gemma-3-1b-it-GGUF --port 8081 --parallel 1 -c 8192
scripts/ask.sh "Hi" > /dev/null   # warm-up, after every server start
```

## 1. Short vs long prompt

**Purpose:** see prefill (TTFT) and decode (TPOT).

```bash
scripts/ask.sh "What is Kubernetes?"
scripts/ask.sh --long
```

## 2. See the cache

**Purpose:** see the server reuse its notes (KV cache).

Restart the server first, then:

```bash
scripts/ask.sh --long "What is a pod?"
scripts/ask.sh --long "What is a node?"
```

## 3. Round-robin

**Purpose:** see the problem: chats move between servers and lose their notes.

```bash
# terminal 1: 3 servers
pkill llama-server
for port in 8081 8082 8083; do
  llama-server -hf ggml-org/gemma-3-1b-it-GGUF --port $port --parallel 1 -c 8192 &
done

# terminal 2: the router
uv run router/router.py round-robin

# terminal 3: the load test
uv run loadtest/loadtest.py
```

Repeat with the RAM cache off: add `--cache-ram 0` to the servers.

## 4. Cache-aware

**Purpose:** fix it: send each chat back to its server.

```bash
# terminal 2: restart the router in cache-aware mode
uv run router/router.py cache-aware

# terminal 3: the load test
uv run loadtest/loadtest.py
```

## 5. Load-aware

**Purpose:** don't overload one server: use a free one when the chat's server is busy.

```bash
# the problem: cache-aware with one very long request
uv run router/router.py cache-aware     # terminal 2
uv run loadtest/loadtest.py --heavy     # terminal 3

# the fix: load-aware (restart the router)
uv run router/router.py load-aware      # terminal 2
uv run loadtest/loadtest.py --heavy     # terminal 3
```

## 6. Compare

**Purpose:** compare the routers with numbers in [results.md](results.md).

```bash
pkill llama-server
```

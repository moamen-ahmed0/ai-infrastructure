# Results

Full results of every test. The short version is in the [README](../README.md).

- Model: `gemma-3-1b-it` (Q4_K_M) with llama.cpp, on one Mac GPU.
- Times change a little from run to run (other apps, heat). Token counts are exact.

## Step 1: Short vs long prompt

One server, after warm-up, with `scripts/ask.sh`.

| | Short ("What is Kubernetes?") | Long (`prompts/long.txt`) |
| --- | --- | --- |
| `cache_n` (reused) | 1 | 1 |
| `prompt_n` (read) | 4 | 1,740 |
| TTFT (`prompt_ms`) | 31 ms | 1,000 ms |
| Reading speed | 127 tokens/s | 1,739 tokens/s |
| TPOT | 6.3 ms | 6.7 ms |

**What it shows:**
- **Prefill sets TTFT.** The long prompt waited 32× longer for its first word.
- **Reading happens in parallel.** 435× more tokens took only 32× more time.
- **Decode sets TPOT, and it doesn't care about prompt length.** About 6.5 ms per token for both.
- **The first request after a start is slower (warm-up).** The very first short prompt took 117 ms instead of 31 ms.

## Step 2: See the cache

Server restarted, then the long text with two different questions.

| | A: "What is a pod?" | B: "What is a node?" |
| --- | --- | --- |
| `cache_n` (reused) | 0 | 1,746 |
| `prompt_n` (read) | 1,748 | 2 |
| TTFT | 574 ms | 21 ms |
| TPOT | 6.5 ms | 6.7 ms |

**What it shows:**
- **Same prompt size (1,748 tokens), very different cost.** B reused everything except the 2 new tokens, so its first word came 27× sooner.
- **The cache only helps reading.** TPOT stayed the same.
- **llama-server also keeps old notes in RAM (`--cache-ram`).** Sending a different prompt doesn't erase them; only a restart does.

## Step 3: Round-robin

- **Servers:** 3 (ports 8081–8083), `--parallel 1 -c 8192`, all sharing one Mac GPU.
- **Router:** round-robin.
- **Load test:** 10 users at the same time, 5 questions each, `temperature: 0`, up to 64 tokens per answer.

### RAM cache on

File: `results/step3-round-robin-ram-on-194322.csv`. Run time: 24 s.

| Turn | `cache_n` | `prompt_n` | TTFT (ms) |
| --- | --- | --- | --- |
| 1 | 1 | 1,768 | 1,600 |
| 2 | 1 | 1,793 | 1,424 |
| 3 | 1,076 | 746 | 353 |
| 4 | 1,811 | 90 | 88 |
| 5 | 1,901 | 79 | 82 |

Follow-ups (turns 2–5): avg TTFT **487 ms**, p95 **1,572 ms**, tokens read **27,087**, cache reuse **64%**.

### RAM cache off (`--cache-ram 0`)

File: `results/step3-round-robin-ram-off-194004.csv`. Run time: 38 s.

| Turn | `cache_n` | `prompt_n` | TTFT (ms) |
| --- | --- | --- | --- |
| 1 | 1 | 1,768 | 1,586 |
| 2 | 1 | 1,793 | 1,489 |
| 3 | 1 | 1,821 | 995 |
| 4 | 1 | 1,900 | 968 |
| 5 | 1 | 1,979 | 1,035 |

Follow-ups (turns 2–5): avg TTFT **1,122 ms**, p95 **1,585 ms**, tokens read **74,934**, cache reuse **0%**.

### On vs off

| | RAM cache on | RAM cache off | Difference |
| --- | --- | --- | --- |
| Avg TTFT | 487 ms | 1,122 ms | 2.3× slower without RAM |
| p95 TTFT | 1,572 ms | 1,585 ms | About the same |
| Tokens read | 27,087 | 74,934 | 2.8× more work without RAM |
| Cache reuse | 64% | 0% | |

### What step 3 shows

- **Round-robin moves chats between servers,** so follow-ups often re-read the whole chat.
- **With the RAM cache on, reuse is luck.** It was 64% here and 53% in an earlier run, because users' messages arrive in a different order each run and land on different servers.
- **With the RAM cache off, reuse is 0% and the work is the same every run.** An earlier RAM-off run also read exactly 74,934 tokens: `temperature: 0` gives the same answers.
- **p95 is high either way.** Some follow-ups always land on a server without the notes.
- **Times change between runs.** That earlier RAM-off run averaged 861 ms, against 1,122 ms here, for exactly the same work. Compare tokens, or runs done close together.
- **Turn 1 is slower here (about 1,600 ms) than in step 2 (574 ms),** because 3 servers share one GPU.

## Step 4: Cache-aware

Same setup as step 3, with the router in cache-aware mode and the RAM cache on.

File: `results/step4-cache-aware-ram-on-195724.csv`. Run time: 16 s.

| Turn | `cache_n` | `prompt_n` | TTFT (ms) |
| --- | --- | --- | --- |
| 1 | 1 | 1,768 | 1,492 |
| 2 | 1,779 | 15 | 78 |
| 3 | 1,806 | 16 | 57 |
| 4 | 1,885 | 16 | 53 |
| 5 | 1,964 | 16 | 47 |

Follow-ups (turns 2–5): avg TTFT **59 ms**, p95 **61 ms**, tokens read **630**, cache reuse **99%**.

### Round-robin vs cache-aware (both with the RAM cache on)

| | Round-robin | Cache-aware | Difference |
| --- | --- | --- | --- |
| Avg TTFT | 487 ms | 59 ms | 8× faster |
| p95 TTFT | 1,572 ms | 61 ms | 26× faster |
| Tokens read | 27,087 | 630 | 43× less work |
| Cache reuse | 64% | 99% | |
| Run time | 24 s | 16 s | |

### What step 4 shows

- **Each follow-up reads only about 16 tokens: the new question.** The previous answer is already in the notes, because the same server wrote it.
- **No more luck.** p95 (61 ms) is about the same as the average (59 ms), so every follow-up is fast.
- **Turn 1 is still slow (about 1.5 s).** A new chat has no notes anywhere; routing can't fix that.
- **The whole run is faster (16 s vs 24 s).** Servers stop repeating work, so the GPU is free for new work.

## Step 5: Load-aware

Same setup, plus one very long request (`--heavy`): user 1's first message asks for 1,500 tokens. It was run once with cache-aware (the problem) and once with load-aware (the fix). The heavy request itself is left out of the numbers.

Files:
- `results/step5-cache-aware-heavy-ram-on-200410.csv` (26 s)
- `results/step5-load-aware-heavy-ram-on-200649.csv` (25 s)

| | Step 4, no heavy request | Cache-aware + heavy | Load-aware + heavy |
| --- | --- | --- | --- |
| Heavy request on | | 8082 | 8081 |
| Users sharing its server | | 7, 8 | none |
| Chats that moved | | 0 | 0 |
| Follow-up avg TTFT | 59 ms | 51 ms | 53 ms |
| Cache reuse | 99% | 99% | 99% |
| Response time avg | 2.9 s | 3.2 s | 3.4 s |
| Response time p95 | 5.3 s | 4.9 s | 4.9 s |
| Response time slowest | 6.1 s | **21.1 s** | **6.5 s** |

Users per server:

| Server | Cache-aware | Load-aware |
| --- | --- | --- |
| 8081 | 2, 4, 5, 9 | 1 (heavy) |
| 8082 | 1 (heavy), 7, 8 | 2, 3, 6, 9, 10 |
| 8083 | 3, 6, 10 | 4, 5, 7, 8 |

### What step 5 shows

- **Cache-aware put users 7 and 8 on the heavy request's server.** They waited about 20 s in line (21.1 s and 19.4 s).
- **Load-aware gave every new chat the least busy server,** so the heavy request had a server to itself. The slowest wait dropped from 21.1 s to 6.5 s.
- **No chat had to move,** so no notes were lost and cache reuse stayed at 99%. Moving only happens when a server gets too busy after a chat is already there.
- **Trade-off:** the other 9 chats shared 2 servers, so the average wait went up a little (3.2 → 3.4 s).
- **Server numbers looked perfect in both runs** (TTFT, cache reuse). Only response time, what users actually wait, showed the problem.
- **p95 missed it as well.** Only 2 of 49 messages were stuck, so you have to look at the slowest.

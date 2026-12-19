# New knowledge

New tools and ideas in this project, explained simply.

## llama.cpp

### What is it?

A free program that runs AI models on your own computer. No cloud, no API key.

An **AI model** is a file of numbers (**weights**) that guesses the next word, again and again, to write an answer. Running it is called **inference**.

Like Docker:
- **Model file** = a Docker image: it sits on disk and does nothing alone
- **llama.cpp** = Docker: it loads the file and runs it
- **llama-server** = `-p 8081`: it opens a port for questions

### The parts

```
Client → llama-server → llama.cpp → Metal → GPU
                            ↑
                     GGUF model file
```

- **GGUF**: the model file
- **llama.cpp**: the engine that runs it (its math library is **GGML**)
- **Metal**: uses the Mac's GPU (NVIDIA uses **CUDA**; with no GPU it uses the CPU, which is slower)
- **llama-server**: the HTTP API
- **Client**: whatever sends the question (`curl`, your app, the router)

### How it answers

1. **Tokenizer:** cuts the text into **tokens** (about ¾ of a word each).
2. **Prefill:** reads all the tokens at once and saves notes (the **KV cache**). This sets **TTFT** (time to first token).
3. **Decode:** writes the answer one token at a time. This sets **TPOT** (time per output token).

### The commands

```bash
brew install llama.cpp
llama-server -hf ggml-org/gemma-3-1b-it-GGUF --port 8081 --parallel 1 -c 8192
```

- `-hf`: download the model (first time only): Gemma 3, 1B weights, `it` = chat model. It's **quantized** (4-bit), so about 4× smaller.
- `--port 8081`: the port
- `--parallel 1`: one question at a time
- `-c 8192`: memory for 8,192 tokens

```bash
curl -s localhost:8081/completion -d '{"prompt": "Hi", "n_predict": 64}' | jq .timings
```

- `/completion`: raw text. For chats, use `/v1/chat/completions`.
- `n_predict`: the most tokens to write
- `jq .timings`: show the numbers

### Reading the numbers

| Field | Meaning |
| --- | --- |
| `cache_n` | Tokens reused from the KV cache |
| `prompt_n` | Tokens read (prefill) |
| `prompt_ms` | Reading time = **TTFT** |
| `prompt_per_token_ms`, `prompt_per_second` | Reading speed |
| `predicted_n` | Tokens written (decode) |
| `predicted_ms` | Writing time |
| `predicted_per_token_ms` | Time per token = **TPOT** |
| `predicted_per_second` | Writing speed = **throughput** |

- **Total wait ≈ TTFT + tokens written × TPOT**
- **Prompt = `cache_n` + `prompt_n`.** Only `prompt_n` costs time.

### Good to know

- Docker on a Mac can't use the GPU, so run llama.cpp directly on the Mac.
- llama-server keeps old notes in RAM (`--cache-ram`, 8 GB by default). Only a restart clears them.
- On Kubernetes, llama-server runs in a pod. `--metrics` gives Prometheus metrics.
- llama.cpp is for Macs and small servers. **vLLM** is for big GPU servers, and it's what LLM-D uses.

### Summary

- llama.cpp runs AI models on your computer; llama-server gives them an API.
- Every answer = **prefill** (read, TTFT) + **decode** (write, TPOT).
- The **KV cache** skips re-reading, but only on the same server.

# New knowledge

New tools and ideas in this project, explained simply.

## llama.cpp

### What is it?

An **AI model** is a big file of numbers (**weights**) that guesses the next word, again and again, to write an answer. Running it to get an answer is called **inference**.

**llama.cpp** is a free program that runs AI models on your own computer. No cloud, no API key.

Think of it like Docker, which you already know:

- **Model file** = a Docker image: it sits on disk and does nothing by itself
- **llama.cpp** = Docker: it loads the file and runs it
- **llama-server** = `-p 8081`: it opens a port so apps can send it questions
- **GPU** = the hardware it all runs on

### The parts

- **GGUF**: the model file. One file with everything the model needs: its weights (the numbers it learned) and its tokenizer (how to cut text into pieces).
- **llama.cpp**: the engine. It loads the GGUF file into memory and runs the steps that turn a question into an answer.
- **GGML**: the math library inside llama.cpp. It does the heavy work: multiplying huge lists of numbers. You never use it directly.
- **Metal**: lets llama.cpp use the Mac's GPU. A GPU does thousands of small math jobs at once, so it's much faster than the CPU for AI. On NVIDIA GPUs the same job is done by **CUDA**. With no GPU, it falls back to the **CPU** (slower).
- **llama-server**: gives the model an HTTP API. It listens on a port (8081), takes questions as JSON and sends answers back, like any web server.
- **Client**: whatever sends the question: `curl`, a Python script or your app. In this project: `curl` first, then the router and the load test.

How they fit together:

```
Client → llama-server → llama.cpp + GGML → Metal → GPU
                             ↑
                      GGUF model file
```

### How it answers

1. The **tokenizer** cuts your text into **tokens** (small pieces, about ¾ of a word).
2. **Prefill:** the model reads all the tokens at once and keeps notes (the **KV cache**). This sets how long you wait for the first word (**TTFT**).
3. **Decode:** it writes the answer one token at a time, using its notes. A **sampler** picks each token (**temperature** = how random). This sets how fast the words come (**TPOT**).
4. The tokens are turned back into text and sent back.

### The commands

```bash
brew install llama.cpp
llama-server -hf ggml-org/gemma-3-1b-it-GGUF --port 8081 --parallel 1 -c 8192
```

- `-hf ...`: download the model from Hugging Face (first time only). Gemma 3, 1 billion weights, `it` = trained to chat.
- `--port 8081`: listen on port 8081
- `--parallel 1`: one question at a time (1 **slot**)
- `-c 8192`: hold up to 8,192 tokens in memory (**context size**)

The model is **quantized** (usually Q4_K_M): weights saved in about 4 bits instead of 16, so about 4× smaller, and only a little less accurate.

```bash
curl -s localhost:8081/completion \
  -d '{"prompt": "Explain Kubernetes in one sentence.", "n_predict": 64}' | jq .timings
```

- `/completion`: continues raw text (quick tests). For chats, use `/v1/chat/completions` (OpenAI style; it formats messages the way the model was trained).
- `"n_predict": 64`: write at most 64 tokens
- `jq .timings`: show the speed numbers (see the next section)

### Reading the numbers

| Part | Field | Meaning |
| --- | --- | --- |
| **Cache** | `cache_n` | Tokens reused from the notes (KV cache), so not read again |
| **Prefill** (reading the prompt) | `prompt_n` | Tokens it had to read |
| | `prompt_ms` | Reading time = **TTFT** (time to first token) |
| | `prompt_per_token_ms` | Reading time per token |
| | `prompt_per_second` | Reading speed |
| **Decode** (writing the answer, one token at a time) | `predicted_n` | Tokens written (max = `n_predict`) |
| | `predicted_ms` | Total writing time |
| | `predicted_per_token_ms` | Time per written token = **TPOT** (time per output token) |
| | `predicted_per_second` | Writing speed = **throughput** (tokens per second) |

**Core formulas:**

- **Total wait for an answer ≈ TTFT + tokens written × TPOT**
- **Prompt size = `cache_n` + `prompt_n`.** Only `prompt_n` costs reading time; cached tokens are free.

### Why it matters for this project

If the next question starts with the same text, the server reuses its notes (KV cache) and reads only the new part. But the notes live on **one** server. If the next question goes to another server, it has to read everything again.

### Good to know

- On a Mac, Docker can't use the GPU, so run llama.cpp directly on the Mac.
- llama.cpp is for Macs and small servers. **vLLM** is for big GPU servers, and it's what LLM-D uses.
- On Kubernetes, llama-server runs in a pod. Add `--metrics` to get Prometheus metrics.
- llama-server also saves older notes in RAM (`--cache-ram`, 8 GB by default). So sending a different prompt doesn't erase them; only a restart does.

### Summary

- llama.cpp runs AI models on your own computer; llama-server gives them an API.
- Every answer = **prefill** (read, sets TTFT) + **decode** (write token by token, sets TPOT).
- The **KV cache** makes repeated prompts fast, but only on the same server.

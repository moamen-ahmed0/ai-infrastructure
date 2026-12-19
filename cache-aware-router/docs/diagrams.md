# Diagrams

## 1. The big picture

Fake users send chats to the router. The router picks one of 3 model servers. Each server has its own notes (KV cache).

```mermaid
flowchart LR
    LT["loadtest.py<br/>10 users × 5 messages"] --> R["router.py<br/>picks a server"]
    R --> S1["llama-server :8081<br/>own KV cache"]
    R --> S2["llama-server :8082<br/>own KV cache"]
    R --> S3["llama-server :8083<br/>own KV cache"]
    S1 & S2 & S3 --> GPU["Mac GPU (Metal)"]
    LT --> RES["results/*.csv"]
```

## 2. Inside one server (steps 1–2)

Prefill reads the question and saves notes. Decode writes the answer one token at a time, using the notes.

```mermaid
flowchart LR
    Q["Question"] --> T["Tokenizer<br/>text → tokens"]
    T --> P["Prefill<br/>read all tokens at once<br/>(sets TTFT)"]
    P --> KV[("KV cache<br/>notes")]
    KV --> D["Decode<br/>write 1 token at a time<br/>(sets TPOT)"]
    D --> A["Answer"]
```

## 3. Round-robin: the problem (step 3)

Each message of the same chat goes to a different server, so the notes are lost.

```mermaid
flowchart LR
    M1["Message 1"] --> S1["Server 1<br/>reads everything<br/>saves notes"]
    M2["Message 2"] --> S2["Server 2<br/>❌ no notes<br/>reads everything again"]
    M3["Message 3"] --> S3["Server 3<br/>❌ no notes<br/>reads everything again"]
```

## 4. Cache-aware: the fix (step 4)

Every message of the same chat goes back to the server that has its notes.

```mermaid
flowchart LR
    M1["Message 1"] -- "reads everything,<br/>saves notes" --> S1["Server 1"]
    M2["Message 2"] -- "✅ reuses notes,<br/>reads only the new part" --> S1
    M3["Message 3"] -- "✅ reuses notes,<br/>reads only the new part" --> S1
```

## 5. Load-aware: how the router decides (step 5)

Use the server with the notes, unless it's too busy.

```mermaid
flowchart TD
    Q["New message"] --> K{"Seen this chat before?"}
    K -- No --> F["Send to the least busy server"]
    K -- Yes --> B{"Is its server too busy?"}
    B -- No --> C["Send to the same server<br/>✅ reuse notes"]
    B -- Yes --> F
```

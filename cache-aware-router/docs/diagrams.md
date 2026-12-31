# Diagrams

## 1. The big picture

Fake users send chats to the router. The router picks one of 3 model servers. Each server has its own notes (KV cache).

![The big picture](images/big-picture.svg)

## 2. Inside one server (steps 1–2)

Prefill reads the question and saves notes. Decode writes the answer one token at a time: it reads the notes, and adds notes for every token it writes. So the next message only needs to read its new part.

![Inside one server](images/inside-server.svg)

## 3. Round-robin: the problem (step 3)

Each message goes to the next server, so most of them find no notes. When the chat comes back to a server it used before, that server's old notes (RAM cache) save part of the work, but only by luck. With 10 users at once, the order changes every run, so the luck changes too.

![Round-robin: the problem](images/round-robin.svg)

## 4. Cache-aware: the fix (step 4)

Every message of the same chat goes back to the server that has its notes.

![Cache-aware: the fix](images/cache-aware.svg)

## 5. Load-aware: how the router decides (step 5)

Use the server with the notes, unless it's too busy. **Busy** = tokens a server still has to write (the `max_tokens` of its requests in progress).

![Load-aware: how the router decides](images/load-aware.svg)

In your step 5 run, no chat had to move: sending new chats to the least busy server was enough.

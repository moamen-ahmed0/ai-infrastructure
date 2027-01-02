# Diagrams

## 1. The big picture

You send commands from your Mac. AWS runs Kubernetes, and the model runs on a GPU machine that you rent by the hour. The load test runs in the cluster too, so your internet doesn't change the numbers.

![The big picture](images/big-picture.svg)

## 2. What is in the GPU memory (step 5)

The model takes most of it, all the time. The rest is for the KV cache: the notes of every chat.

![What is in the GPU memory](images/gpu-memory.svg)

## 3. Batching (steps 7 and 8)

The same GPU, the same model, the same 20 users. Only one setting changes: how many requests it answers at the same time.

![Batching](images/batching.svg)

## 4. Three ways to start (steps 5, 8 and 9)

What is already on the machine doesn't need to be downloaded again. You measure the times with `scripts/startup_time.py`.

![Three ways to start](images/three-starts.svg)

## 5. When you pay (steps 3 to 11)

The cost depends on the time, not on the number of questions.

![When you pay](images/cost.svg)

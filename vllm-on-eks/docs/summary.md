# Summary

## What we built

One real vLLM server with a real model (Qwen3-1.7B), on the cheapest rented GPU machine in AWS EKS. We run the same load test as with the simulator, and measure how long a real start takes.

## What we learned

Fill this in after the tests. Numbers: [results.md](results.md)

## Best practices

- **Delete it the same day.** Forgotten, this small cluster costs about $10 per day.
- **A budget alert is not a limit.** It sends an email, hours late. It stops nothing.
- **Ask for the GPU quota early.** Without it, you can't rent the machine.
- **Use Spot for tests.** About half the price, but AWS can take the machine back.
- **Choose the GPU by its memory.** The model must fit, with room left for the KV cache.
- **Let vLLM answer many at once.** With 4 at a time, most of a real GPU does nothing.
- **Keep the model on the machine.** The next pod there doesn't download it again.
- **Don't put vLLM on the internet.** We use a Service inside the cluster, because it has no login.
- **Write exact versions** (`v0.36.0`, not `latest`), so the next run is the same.

## How real teams do it

- **Karpenter** or **Cluster Autoscaler** adds and removes the GPU machines.
- They keep **a spare pod** ready, because a new one takes minutes.
- They put the image and the model on the machine before it's needed.
- They use **Spot** machines for work that can stop, and normal ones for users who are waiting.

## What we don't test

- **Real users.** Ours all ask the same short question, and every answer has 150 tokens.
- **Long chats.** They need much more KV cache.
- **Autoscaling and the llm-d router** on real GPUs.
- **Good answers.** We only measure speed, and a small model makes more mistakes.
- **A bigger model** (7-8B). It needs a GPU with 24 GB, such as `g6.xlarge`, for about 2 to 3 times the price.

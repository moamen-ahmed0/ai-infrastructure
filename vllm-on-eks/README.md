# Real vLLM on a rented GPU

**Status:** Ready to run

Run the same load test as before, but with a **real model** on a **real GPU**. It runs on AWS EKS and costs about $0.40 per hour.

## The problem

Until now, every model server was a simulator. It pretends to write words, and it starts in seconds. So we don't know:

- How long does a real model need to load?
- How fast does a real GPU answer 20 users?
- Were the simulator's numbers close to the real ones?

## The fix

Rent the cheapest GPU machine for a few hours, start the real vLLM on it with a small model, run the same test, and delete everything the same day.

## To do

Commands: [Steps](docs/steps.md)

- [ ] 1. Ask AWS for a GPU (do this days before)
- [ ] 2. Set a budget alert
- [ ] 3. Create the cluster
- [ ] 4. Check the GPU
- [ ] 5. Start vLLM, and measure the loading time
- [ ] 6. Ask a question
- [ ] 7. Load test: 4 at a time
- [ ] 8. Load test: 32 at a time
- [ ] 9. Lose the machine, and get a new one
- [ ] 10. Compare with the simulator
- [ ] 11. Delete everything

## Docs

- [Steps](docs/steps.md): the commands for each step
- [New knowledge](docs/knowledge.md): new tools and ideas (EKS, GPUs in Kubernetes, vLLM, GPU memory, batching, speed numbers, cost safety)
- [Diagrams](docs/diagrams.md): how it works, in pictures
- [Results](docs/results.md): full results of every test
- [Summary](docs/summary.md): what we built, best practices

From other projects: [KV cache, prefill and decode](../cache-aware-router/docs/knowledge.md#llamacpp) · [cold start](../llm-autoscaling-on-kind/docs/knowledge.md#cold-start) · [Pending pods](../mcp-server-on-kind/docs/knowledge.md#events-and-pending-pods)

Official docs: [vLLM](https://docs.vllm.ai) · [eksctl](https://docs.aws.amazon.com/eks/latest/eksctl/what-is-eksctl.html) · [GPUs on EKS](https://docs.aws.amazon.com/eks/latest/userguide/device-management-nvidia.html) · [the model, Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B)

## Folders

```
docs/       steps, new knowledge, diagrams, results, summary
eks/
  cluster.yaml         step 3: the cluster and its GPU machine
k8s/
  model-server.yaml    step 5: vLLM with a real model
scripts/
  budget.sh            step 2
  startup_time.py      steps 5, 8 and 9: how long the start took
  load.sh              steps 7 and 8: runs loadtest.py in the cluster
  loadtest.py          the test: 20 users, 90 seconds
results/    test output
```

## Results

Not run yet. Details: [Results](docs/results.md)

**The load test** (20 users ask questions for 90 seconds, 1 pod):

| | Simulator, 4 at a time | Real, 4 at a time (step 7) | Real, 32 at a time (step 8) |
| --- | --- | --- | --- |
| Questions answered | 128 | | |
| Average answer time | 15.4 s | | |
| Slowest answer | 16.5 s | | |
| Average time to first word | not measured | | |
| Tokens per second, all users | not measured | | |

**The start of a pod:**

| | First start (step 5) | Same machine again (step 8) | New machine (step 9) |
| --- | --- | --- | --- |
| Wait for a machine | | | |
| Get the image | | | |
| Load the model | | | |
| Total | | | |

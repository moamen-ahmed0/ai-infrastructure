# llm-d on kind

Run the real version of the router from [cache-aware-router](../cache-aware-router/), the **llm-d router**, on Kubernetes on a Mac, with simulated GPUs. Then compare it with plain Kubernetes load balancing.

## The problem

In project 1 we built a cache-aware router by hand. In production you use a real one: the llm-d router picks a model server for every request by **cache** and **load**. Does it really keep requests on the server that has their notes (KV cache)? And how does it compare to a normal Kubernetes Service?

## The setup

- **Cluster:** kind (Kubernetes in Docker) on the Mac. No GPU.
- **Model servers:** 2 pods running llm-d's **vLLM simulator**. It acts like vLLM on a GPU: same API, same metrics, no model download.
- **llm-d router:** EPP + Envoy, from llm-d's official [optimized baseline](https://github.com/llm-d/llm-d/tree/main/guides/optimized-baseline) guide: prefix-cache aware and load-aware.
- **To compare:** a plain Kubernetes Service in front of the same 2 pods.

## Docs

- [Steps](docs/steps.md): setup and how to run each step
- [Diagrams](docs/diagrams.md): how it works, in pictures
- [New knowledge](docs/knowledge.md): new tools and ideas (llm-d router, vLLM simulator)
- [Results](docs/results.md): full results of every test
- [Summary](docs/summary.md): what we learned, best practices

## Folders

```
docs/       steps, diagrams, new knowledge, results, summary
scripts/    settings and test scripts
k8s/        our own Kubernetes files
results/    test output
```

## Results

Not run yet.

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

10 requests with the same long beginning (step 5):

| | llm-d router | Plain Service |
| --- | --- | --- |
| Requests per pod | 10 / 0 | 6 / 4 |
| Cache hit rate | **89%** | 79% |
| Tokens read from scratch | 1,826 | 3,522 |

10 users chatting at the same time, 5 questions each (step 6):

| | llm-d router | Plain Service |
| --- | --- | --- |
| Requests per pod | 25 / 25 | 25 / 25 |
| Chats that stayed on one pod | **10 of 10** | 1 of 10 |
| Cache hit rate (questions 2 to 5) | **97%** | 75% |
| Time to first token, average | **29 ms** | 52 ms |

The router kept each chat on the pod that had its cache.

One very long question keeps a pod busy while 9 users start chatting (step 7):

| | llm-d router | Plain Service |
| --- | --- | --- |
| Messages sent to the busy pod | **0 of 23** | 14 of 21 |
| Chats that stayed on one pod | **9 of 9** | 0 of 9 |

The router sent every chat to the free pod. Full numbers: [Results](docs/results.md).

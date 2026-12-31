# New knowledge

New tools and ideas in this project, explained simply.

## llm-d router

The real version of the router you built in project 1. It runs on Kubernetes and sends each request to the best pod, by **cache** and **load**.

**The parts:**

- **Envoy:** the front door. It carries the request.
- **EPP (Endpoint Picker):** the brain. It chooses the pod. Only the EPP knows each pod's cache and load.
- **InferencePool:** a setting. It tells the EPP which pods it can choose from (by label and port). Requests don't go through it.
- **Model servers:** the pods that answer (here: the vLLM simulator).

Like a taxi company: the InferencePool is the list of drivers working today, and the EPP is the dispatcher who knows where they are and how busy they are.

**How the EPP knows:**

- **Cache:** it remembers which prompts it sent to which pod. It's a good guess, not a look inside the pod.
- **Load:** it counts the text each pod still has to **read**, and checks the pod's `/metrics`. Long answers don't count, unless you turn on `addEstimatedOutputTokens`.

**How the EPP picks:**

1. Keep the pods that probably have the start of the prompt in cache. If they're too busy, keep all pods.
2. From those, pick the pod with the least text to read.

**Two ways to run it:** *standalone* (this project: Envoy and the EPP in one pod) or *gateway* (a Kubernetes Gateway is the front door).

## vLLM simulator

- A fake vLLM: same API and metrics, but no GPU and no real model. The answers are random text.
- It also fakes the timing and the KV cache, so we can test the router on a laptop.

## Kubernetes Service

A normal Service picks a pod at **random**, once per connection. It doesn't know about cache or load.

> **Note: headless Service**
>
> - A Service with `clusterIP: None`. It doesn't pick a pod.
> - DNS gives your app the addresses of all the pods, and the **app** chooses.
> - With a StatefulSet, each pod also has its own name, like `db-0.db`. Useful for databases, when you need one exact pod.
> - Our cluster has one too: `optimized-baseline-epp-model-servers` (`kubectl get svc` shows `None` as its IP).

## Kubernetes tools we used

- **kind:** a Kubernetes cluster inside Docker, on your laptop.
- **Helm:** installs an app from a ready package (a chart). It installed the router and the InferencePool.
- **Kustomize** (`kubectl apply -k`): applies a folder of YAML files. It started the model servers.
- **CRD:** adds a new resource type to Kubernetes. The Gateway API Inference Extension adds `InferencePool`.

## Metrics to watch

- `vllm:request_success_total`: requests the pod finished
- `vllm:prefix_cache_queries_total`: prompt tokens it looked for in its cache
- `vllm:prefix_cache_hits_total`: tokens it found there
- **Cache hit rate = hits ÷ queries**

## Summary

- **Envoy** carries the request, the **EPP** chooses the pod, and the **InferencePool** says which pods are allowed.
- The router picks by cache and load. A normal Service picks at random, so chats lose their cache.
- The **vLLM simulator** lets you test it all without a GPU.

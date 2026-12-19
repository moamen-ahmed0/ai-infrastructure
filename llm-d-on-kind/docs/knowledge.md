# New knowledge

New tools and ideas in this project, explained simply.

## llm-d router

### What is it?

The real version of the router you built in project 1. It runs on Kubernetes and picks a model server pod for every request, by **cache** and **load**.

Like an Ingress controller that understands LLMs: an Ingress only spreads requests, while the llm-d router also checks which pod already has the prompt's notes (KV cache) and how busy each pod is.

### The parts

- **Envoy:** the proxy that receives requests (the front door).
- **EPP (Endpoint Picker):** the brain. For every request, Envoy asks it: "which pod?"
- **Model servers:** pods running vLLM (here: the vLLM simulator).
- **InferencePool:** a Kubernetes resource that lists the model server pods the EPP can pick from, like a Service's selector.

**Standalone mode** (this project): Envoy runs as a sidecar in the EPP's pod. **Gateway mode:** a Kubernetes Gateway (Istio, agentgateway, GKE) is the front door instead.

### How the EPP picks a pod

1. **Prefix-cache affinity filter:** keeps the pods that probably have the start of this prompt in their cache. If those pods are too busy (**saturation override**), it keeps all pods instead.
2. **Token-load scorer:** from those, picks the pod with the least prefill work.

| Project 1 (`router.py`) | llm-d router |
| --- | --- |
| Chat ID → server | Prefix matching (no chat ID needed) |
| Load = `max_tokens` guess | Load = real prefill work per pod |
| `TOO_BUSY = 512` | Saturation override |

## vLLM simulator (llm-d-inference-sim)

- A fake vLLM: the same API and metrics, but no GPU and no model. It answers with random text.
- It fakes the timing: time to first token, time per token, and slower answers under load.
- It keeps a fake KV cache (`--enable-kvcache`), so cache hits show up in its metrics.
- In this guide it pretends to be `Qwen/Qwen3-32B` on an H100 GPU.

## Gateway API Inference Extension

- A Kubernetes add-on (CRDs) for routing AI requests. It adds `InferencePool` and a few other resources.
- Installed once per cluster: `kubectl apply -f .../v1-manifests.yaml`.

## Metrics to watch

| Metric | Meaning |
| --- | --- |
| `vllm:request_success_total` | Requests the pod finished |
| `vllm:prefix_cache_queries_total` | Prompt tokens it looked up in its cache |
| `vllm:prefix_cache_hits_total` | Of those, tokens found in the cache |

- **Cache hit rate = hits ÷ queries**

## Summary

- The llm-d router = **Envoy** (front door) + **EPP** (brain), picking pods by cache and load.
- The **vLLM simulator** lets you test it all on a laptop: no GPU, the real API and metrics.
- It's project 1's router done for real: prefix matching instead of chat IDs, and real load instead of guesses.

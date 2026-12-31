# New knowledge

New tools and ideas in this project, explained simply. (The llm-d router, the vLLM simulator, kind and Helm are explained in [llm-d-on-kind](../../llm-d-on-kind/docs/knowledge.md).)

## Autoscaling

Changing the number of pods automatically: more when it's busy, fewer when it's quiet.

Like a supermarket: when the lines get long, the manager opens more checkouts. The question is what the manager **looks at**: the length of the lines, or something else?

- **Too few pods:** users wait.
- **Too many pods:** you pay for GPUs that do nothing.

## Prometheus

Collects numbers (**metrics**) and saves them with the time.

- Every pod shows its numbers on a page, `/metrics`. Prometheus reads that page again and again (here: every 5 seconds).
- **PodMonitor:** a setting that tells Prometheus which pods to read.
- **PromQL:** the language for asking questions. `sum(vllm:num_requests_waiting)` = how many requests are waiting in all pods together.

## Grafana

Draws the numbers from Prometheus as charts. It doesn't collect anything itself.

- **Panel:** one chart, made from one or more queries.
- **Dashboard:** a page of panels.
- **Dashboard as code:** the dashboard is a file, `k8s/dashboard.yaml`, not clicks in the browser. It's a ConfigMap with the label `grafana_dashboard: "1"`, and Grafana loads every ConfigMap with that label. A new cluster gets the same dashboard with one command.

## HPA (Horizontal Pod Autoscaler)

The autoscaler inside Kubernetes. *Horizontal* = more pods, not bigger pods.

- It checks about every 15 seconds and compares a number with a target, for example CPU at 50%.
- **50% of what?** Of the CPU the pod asked for (`requests: cpu: 100m`).
- It gets the CPU from **metrics-server**, a small extra tool that kind doesn't include.
- **The problem for LLMs:** the work happens on the GPU, and CPU doesn't tell you how many users are waiting.

## KEDA

Lets Kubernetes scale on almost any number: a queue, a database, or a Prometheus query.

- **ScaledObject:** the setting. It says what to scale, the query, the target, and the minimum and maximum pods.
- KEDA doesn't replace the HPA. It creates one and gives it the number.
- **Our rule:** (waiting + running) ÷ 4, rounded up. One pod answers 4 requests at a time, so 20 requests need 5 pods.
- **Why count running too?** If we only counted waiting, the number would drop to 0 when the line is empty, and KEDA would remove pods that are still busy.
- It can also scale to 0 pods, which a normal HPA doesn't do by default. We keep at least 1.

**Slow to remove pods, on purpose:** `stabilizationWindowSeconds: 60` makes it wait until the number has been low for 60 seconds. Without it, pods could go up and down all the time.

**Use one scaler at a time.** Two scalers on the same Deployment fight each other.

## Cold start

The time from "we need a new pod" to "the pod can answer". For a real LLM it can take minutes: get a GPU machine, download the image, load the model into GPU memory.

- **Readiness probe:** Kubernetes asks the pod "are you ready?". Until it says yes, the Service sends it nothing.
- **Users already in line don't move.** A plain Service picks the pod when the request arrives, so a new pod only helps **new** requests.
- **What helps:** keep a spare pod running, load the model from a fast disk, or start scaling earlier.

In this project, `--startup-duration=30s` makes the simulator pretend to load a model.

## Flow control

The llm-d router keeps the line **itself**, instead of sending every request to a pod right away. It's a setting in the router, off by default.

Like a bank with one line for all the counters: when a new counter opens, the next person in line goes there. With a plain Service, you pick a counter when you walk in, and you're stuck in its line.

- **Free place:** the router counts how many requests it sent to each pod. `maxConcurrency: 4` means a pod with 4 is full.
- **All pods full?** The request waits in the router. The first to arrive is the first to go.
- **A new pod is ready?** It has 4 free places, so 4 users from the line go there at once.
- **KEDA** now asks the router: waiting in the router + already sent to a pod. One router counts everything, so no user is counted twice.
- **The limit:** a request waits 60 seconds at most, then it fails. With a real model that loads for minutes, set `defaultRequestTTL` higher.

## Metrics to watch

- `vllm:num_requests_waiting`: requests in line
- `vllm:num_requests_running`: requests being answered now
- `llm_d_epp_flow_control_queue_size`: requests in line in the router
- `llm_d_epp_request_running`: requests the router already sent to a pod
- `vllm:time_to_first_token_seconds`: how long until the first word, including the wait in line
- **p95:** 95 of 100 requests were faster than this. It shows the slow ones, which an average hides. Prometheus only **estimates** it, so we chart the average, which is exact.

## Summary

- **Prometheus** collects the numbers, **Grafana** draws them, and **KEDA** uses them to choose the number of pods.
- For LLMs, scale on the **requests** (waiting + running), because CPU doesn't show the line.
- A new pod helps only when its model is loaded, so **cold start** decides how long users wait. With **flow control**, it can also help users already in line.

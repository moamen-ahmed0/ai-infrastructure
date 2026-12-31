# LLM autoscaling on kind

**Status:** Done

Add and remove LLM servers automatically, based on how many requests they have, and watch it in Grafana. It runs on a Mac with simulated GPUs.

## The problem

Kubernetes usually adds pods when the **CPU** is busy. An LLM server does its work on the **GPU**, so the CPU can look quiet while users wait in line. What happens if we scale on the **number of requests** instead?

## To do

Commands: [Steps](docs/steps.md)

- [x] 1. Create the cluster
- [x] 2. Start one model server
- [x] 3. Install Prometheus and Grafana, and open the dashboard
- [x] 4. Run the load test with no scaling
- [x] 5. Scale on CPU
- [x] 6. Scale on requests with KEDA
- [x] 7. Slow start (cold start)
- [x] 8. Put the llm-d router in front
- [x] 9. Compare the results
- [ ] 10. Clean up

## Docs

- [Steps](docs/steps.md): the commands for each step
- [New knowledge](docs/knowledge.md): new tools and ideas (Prometheus, Grafana, HPA, KEDA, cold start, flow control)
- [Diagrams](docs/diagrams.md): how it works, in pictures
- [Results](docs/results.md): full results of every test
- [Summary](docs/summary.md): what we learned, best practices

## Folders

```
docs/       steps, new knowledge, diagrams, results, summary
k8s/        Kubernetes files
  model-server.yaml        step 2
  monitoring-values.yaml   step 3
  pod-monitor.yaml         step 3
  dashboard.yaml           step 3
  scale-on-cpu.yaml        step 5
  scale-on-requests.yaml   step 6
  router-values.yaml       step 8
  scale-on-router.yaml     step 8
scripts/
  load.sh                  step 4
results/    test output
```

## Results

In each test, 20 users ask questions for 90 seconds. Details: [Results](docs/results.md)

| | No scaling | CPU | Requests | Requests + slow start | Requests + router |
| --- | --- | --- | --- | --- | --- |
| Questions answered | 128 | 128 | 426 | 261 | 528 |
| Average answer time | 15.4 s | 15.4 s | 4.3 s | 7.0 s | 3.5 s |
| Slowest answer | 16.5 s | 16.4 s | 16.3 s | 16.4 s | 10.4 s |
| Most pods | 1 | 1 | 6 | 5 | 5 |
| Time until the first new pod is ready | no new pod | no new pod | 7 s | 41 s | 9 s |

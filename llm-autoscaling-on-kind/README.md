# LLM autoscaling on kind

**Status:** To do

Add and remove LLM servers automatically, based on how many requests they have, and watch it in Grafana. It runs on a Mac with simulated GPUs.

## The problem

Kubernetes usually adds pods when the **CPU** is busy. An LLM server does its work on the **GPU**, so the CPU can look quiet while users wait in line. What happens if we scale on the **number of requests** instead?

## To do

Commands: [Steps](docs/steps.md)

- [ ] 1. Create the cluster
- [ ] 2. Start one model server
- [ ] 3. Install Prometheus and Grafana, and open the dashboard
- [ ] 4. Run the load test with no scaling
- [ ] 5. Scale on CPU
- [ ] 6. Scale on requests with KEDA
- [ ] 7. Slow start (cold start)
- [ ] 8. Compare the results
- [ ] 9. Clean up

## Docs

- [Steps](docs/steps.md): the commands for each step
- [New knowledge](docs/knowledge.md): new tools and ideas (Prometheus, Grafana, HPA, KEDA, cold start)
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
scripts/
  load.sh                  step 4
results/    test output
```

## Results

Fill this in after each test:

| | No scaling | CPU | Requests | Requests + slow start |
| --- | --- | --- | --- | --- |
| Questions answered | | | | |
| Average answer time | | | | |
| Slowest answer | | | | |
| Most pods | | | | |
| Time until the first new pod is ready | | | | |

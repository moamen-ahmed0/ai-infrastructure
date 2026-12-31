# Summary

## What we built

## What we learned

## Best practices

## What we didn't test

## Next

**Put the llm-d router in front of the autoscaled pods.**

- **Why:** compare the slowest answer in steps 4 and 6. New pods don't help the users who are already in line, because a plain Service can't move them to another pod.
- **The idea:** the router holds the line itself (**flow control**) and sends each request when a pod has room. KEDA then scales on the router's line.
- **Guides:** [flow control](https://github.com/llm-d/llm-d/tree/main/guides/flow-control) and [KEDA with the llm-d router](https://github.com/llm-d/llm-d/tree/main/guides/workload-autoscaling/keda-epp)

After that, as new projects:

1. **Read-only MCP server:** ask an AI assistant "why is the line growing?" and let it check Prometheus and the cluster.
2. **Real vLLM on a rented GPU:** run the same tests with a real model and real loading times.

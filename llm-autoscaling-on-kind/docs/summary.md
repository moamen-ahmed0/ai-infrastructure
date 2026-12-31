# Summary

## What we built

Simulated LLM servers on Kubernetes on a Mac, with a number of pods that changes by itself. We ran the same test 5 times: 20 users asking questions for 90 seconds.

| | No scaling | CPU | Requests | Requests + slow start | Requests + router |
| --- | --- | --- | --- | --- | --- |
| Questions answered | 128 | 128 | 426 | 261 | **528** |
| Average answer time | 15.4 s | 15.4 s | 4.3 s | 7.0 s | **3.5 s** |
| Slowest answer | 16.5 s | 16.4 s | 16.3 s | 16.4 s | **10.4 s** |
| Most pods | 1 | 1 | 6 | 5 | 5 |

Numbers: [results.md](results.md)

## What we learned

1. **CPU is the wrong number for LLMs.** 16 users were waiting, and the CPU was at 12%. The HPA added no pods.
2. **The number of requests is the right one.** KEDA counted waiting + running, and we answered 3.3 times more questions.
3. **A slow start costs a lot.** KEDA asked for new pods after about 5 seconds, but they needed about 35 seconds to start and load. We answered 39% fewer questions than with a fast start.
4. **With a plain Service, new pods don't help the users already in line.** They are stuck in the first pod, so the slowest answer stayed at about 16 seconds.
5. **With the router, they do.** The line is in front of all the pods, so new pods take the next users right away.
6. **Count in one place.** Prometheus once counted 24 requests from 20 users when it read every pod. The router always counted 20.

## Best practices

- **Scale LLM servers on requests,** not on CPU.
- **Count waiting + running.** With only waiting, busy pods would be removed when the line is empty.
- **Keep the line in the router** (flow control), not in the pods.
- **Make new pods ready faster:** keep a spare pod running, or load the model from a fast disk.
- **Remove pods slowly,** so the number doesn't go up and down all the time.
- **Use one scaler at a time** for each Deployment.

## What we didn't test

- **Real speed:** the times are simulated. A real model can take minutes to load.
- **The router with a slow start:** we only tried it with a fast start.
- **Each test ran once,** so small differences don't mean much.

## Next

As new projects:

1. **Read-only MCP server:** ask an AI assistant "why is the line growing?" and let it check Prometheus and the cluster.
2. **Real vLLM on a rented GPU:** run the same tests with a real model and real loading times.

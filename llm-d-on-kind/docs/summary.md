# Summary

## What we built

The llm-d router (Envoy + EPP) in front of 2 simulated vLLM pods, on Kubernetes on a Mac. We compared it with a plain Kubernetes Service, with 10 users chatting at the same time.

| | llm-d router | Plain Service |
| --- | --- | --- |
| How it picks a pod | By cache and load | Without looking at cache or load |
| Requests per pod | 25 / 25 | 25 / 25 |
| Chats that stayed on one pod | **10 of 10** | 1 of 10 |
| Cache hit rate (questions 2 to 5) | **97%** | 75% |
| Tokens read from scratch (questions 2 to 5) | **1,961** | 17,940 |
| Time to first token, average | **29 ms** | 52 ms |

Numbers: [results.md](results.md)

## What we learned

1. **An equal split isn't enough.** Both sides split the requests 25 / 25, but the plain Service read about 9x more tokens from scratch.
2. **Envoy carries the request, the EPP chooses the pod.**
3. **No chat ID is needed.** The EPP looks at the start of the prompt to find the pod that probably has it in cache.
4. **The router avoids a busy pod.** While one pod was reading a very long question, it got 0 of 23 new messages. With the plain Service, it got 14 of 21.
5. **"Busy" here means text still to read.** With this setup, the router doesn't count long answers.
6. **It's the same idea as project 1:** pick the server by cache and load.

## Best practices

- **Don't put a plain Service in front of LLM pods for chat traffic.** Use a router that knows about cache and load.
- **Look at the cache hit rate and tokens read,** not only at requests per pod.
- **Start each test clean:** restart the pods, or use new chat IDs.
- **Send test traffic from inside the cluster.** `kubectl port-forward` to a Service always uses one pod, so it would hide the difference.

## What we didn't test

- **Real speed:** the times are simulated. Only a real GPU shows real times.
- **Moving a chat:** new chats avoided the busy pod, but we didn't see the router move a chat that already had its cache there.

## Next

Make the router count long answers too (the `addEstimatedOutputTokens` setting), then try project 1's test again: one very long answer.

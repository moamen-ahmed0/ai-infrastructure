# Results

Full results of every test. The short version is in the [README](../README.md).

## Step 4: Send a request

It works: the request went through the router to a model server, and an answer came back.

| | |
| --- | --- |
| Model | `Qwen/Qwen3-32B` (simulated) |
| Question | 5 tokens |
| Answer | 23 tokens |
| Found in cache | 0 tokens (first request) |

The answer was "Alas, poor Yorick!...". That's normal: the simulator returns ready-made sentences.

## Step 5: llm-d router vs plain Service

10 requests with the same long beginning. The model servers were restarted before each test, so the counters and caches started from zero.

| | llm-d router | Plain Service |
| --- | --- | --- |
| Requests on pod 1 | 10 | 6 |
| Requests on pod 2 | 0 | 4 |
| Tokens checked | 17,090 | 17,090 |
| Tokens found in cache | 15,264 | 13,568 |
| **Cache hit rate** | **89%** | **79%** |
| Tokens read from scratch | 1,826 | 3,522 |

- **Router:** all requests went to one pod, so the long beginning was read once.
- **Plain Service:** it doesn't know what each pod has in its cache. It used both pods, so the long beginning was read twice, and about 2x more tokens were read from scratch.

## Step 6: Many chats

10 users at the same time, 5 questions each (50 requests).

| | llm-d router | Plain Service |
| --- | --- | --- |
| Requests per pod | 25 / 25 | 25 / 25 |
| Chats that stayed on one pod | **10 of 10** | 1 of 10 |
| Cache hit rate, questions 2 to 5 | **97%** | 75% |
| Tokens read from scratch, questions 2 to 5 | 1,961 | 17,940 |
| Time to first token, average | 29 ms | 52 ms |
| Time to first token, p95 | 39 ms | 143 ms |

- **Router:** every chat stayed on its pod, and the load was still split equally.
- **Plain Service:** it also split the load equally, but 9 of 10 chats moved between pods, so about 9x more tokens were read from scratch.
- The times are simulated, so compare them with each other, not with a real GPU.

Files: `results/step6-router-043235.csv` and `results/step6-service-043411.csv`.

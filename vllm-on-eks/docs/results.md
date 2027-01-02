# Results

Not run yet. Write the full numbers of every test here. The output files are in `results/`.

## The first start (step 5)

| | |
| --- | --- |
| Wait for a machine | |
| Get the image | |
| Load the model | |
| Total | |
| Loading the weights (from the logs) | |
| Room for the KV cache (from the logs) | |
| GPU memory in use (`nvidia-smi`) | |

## 4 at a time (step 7)

20 users, 90 seconds, 1 pod. The simulator's numbers are from [llm-autoscaling-on-kind](../../llm-autoscaling-on-kind/docs/results.md#no-scaling-step-4).

| | Simulator | Real |
| --- | --- | --- |
| Questions answered | 128 (0 failed) | |
| Average time to first word | not measured | |
| Average answer time | 15.4 s | |
| Slowest answer | 16.5 s | |
| Tokens per second, all users | not measured | |
| Tokens per second, one user | not measured | |
| Requests running / waiting | 4 / 16 | |

## 32 at a time (step 8)

| | 4 at a time | 32 at a time |
| --- | --- | --- |
| Questions answered | | |
| Average time to first word | | |
| Average answer time | | |
| Slowest answer | | |
| Tokens per second, all users | | |
| Tokens per second, one user | | |
| Requests running / waiting | | |
| KV cache in use | | |

## Three ways to start (steps 5, 8 and 9)

| | First start | Same machine again | New machine |
| --- | --- | --- | --- |
| Wait for a machine | | | |
| Get the image | | | |
| Load the model | | | |
| Total | | | |

## The cost (step 11)

| | |
| --- | --- |
| Hours from step 3 to step 11 | |
| Cost in AWS Billing, the next day | |

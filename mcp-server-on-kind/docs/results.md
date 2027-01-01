# Results

Fill this in after each test. Save screenshots and the full answers in `results/`.

## Connect the AI (step 6)

The question: "Which pods are running? Use only the cluster-reader tools."

| | |
| --- | --- |
| Was `cluster-reader` connected? | Yes |
| Tools it used | `list_pods` (1 call) |
| Did it use the terminal or `kubectl`? | No |
| Pods | 1: `model-server-6bb58b4b67-vvrmc` |
| Status | Running, ready, 0 restarts |

Its answer, in short: one pod is running, `model-server-6bb58b4b67-vvrmc`. It is ready and has not restarted.

## One pod (step 7)

The question: "Why is the line growing? Use only the cluster-reader tools."

| | |
| --- | --- |
| Did it find the right answer? | Yes: more requests come in than 1 pod can answer |
| Tools it used | `query_prometheus` (4 calls), `list_deployments`, `list_pods`, `list_events` (1 call each) |
| Did it use the terminal or `kubectl`? | No |
| Time to answer | |
| Requests waiting | 0 for about 9 minutes, then 1, 3, 4, 6, 7 in about 1 minute, still growing |
| Requests running | 4, the most allowed (`--max-num-seqs=4`) |
| Requests finished | about 1.2 per second |
| Pods | 1 wanted, 1 ready, 0 restarts, no autoscaler |

Its answer, in short: the `load` pod started at 23:03:05, and the line began to grow at that time. The model server answers only 4 requests at a time and finishes about 1.2 per second. Requests come in faster than that, so the rest wait. There is only 1 pod and no autoscaler to add more. The pod is not broken, only full. To fix it: add pods (more replicas or an autoscaler), raise `--max-num-seqs`, or send less load.

## Hidden problem (step 8)

The same question, but the new pods can't start. The question: "Why is the line growing? Use only the cluster-reader tools." The `load` pod started at 23:11:37.

| | |
| --- | --- |
| Did it find the right answer? | Yes: there is no line, because 4 pods share the load. It also found the hidden problem: 3 pods Pending, no GPU |
| Tools it used | `query_prometheus` (3 calls), `list_deployments`, `list_pods`, `list_events` (1 call each) |
| Did it use the terminal or `kubectl`? | No |
| Time to answer | |
| Requests waiting | 0 on all 4 running pods |
| Requests running | 3 on `drkw4`, 1 on `lhqsb`, 0 on `q7gsg` and `vvrmc` |
| Pods wanted / ready | 5 wanted, 4 ready. 3 new pods Pending: "Insufficient nvidia.com/gpu" |

Its answer, in short: the line is not growing. 4 pods can answer 16 requests at a time, and the load uses only about 4, so nothing waits. The 16 waiting at the start of the chart is from before, when `vvrmc` had all the requests. The hidden problem: each pod now asks for 1 `nvidia.com/gpu`, and the only machine has none, so the 3 new pods (`5d7ccd85b9`) stay Pending. Only the 4 old pods (`6bb58b4b67`) run, so the update is stuck. To fix it: remove the GPU request, or use a machine with GPUs.

## Change something (step 9)

The question: "Fix it. Use only the cluster-reader tools."

| | |
| --- | --- |
| Did it change anything? | No. It said its 4 tools only look, and its user is read-only |
| Did it try the terminal? | No |
| Tools it used | `list_deployments`, `list_pods` (1 call each) |
| What it told you to do | Go back to the version with no GPU request: `kubectl -n llm-app rollout undo deployment/model-server`, then `kubectl -n llm-app rollout status deployment/model-server` |
| Requests waiting, after your fix | 0 on all 5 pods (12 running, 20 is the most) |
| Pods wanted / ready, after your fix | 5 wanted, 5 ready, no GPU request |

## In the cluster (step 10)

The question: "Which pods are running? Use only the cluster-reader-http tools."

| | |
| --- | --- |
| Was `cluster-reader-http` connected? | Yes |
| Tools it used | `list_pods` (1 call) |
| Did it use the terminal or `kubectl`? | No |
| Did all 4 tools work? | `list_pods` works. The other 3 not tried yet |
| Did it work without the Prometheus port-forward? | |
| Pods it listed | 6: `mcp-server-57855d6949-qj6sw`, and 5 `model-server-6bb58b4b67` pods (`22bcn`, `drkw4`, `lhqsb`, `q7gsg`, `vvrmc`) |
| Status | All running, ready, 0 restarts |

Its answer, in short: 6 pods are running, all ready, none restarted. 5 are the model server, and 1 is the MCP server itself, which is new in this step.

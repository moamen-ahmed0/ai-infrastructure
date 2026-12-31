# Results

Full numbers of every test. Save screenshots and raw output in `results/`.

## No scaling (step 4)

20 users asked questions for 90 seconds, with only 1 pod.

| | |
| --- | --- |
| Questions answered | 128 (0 failed) |
| Average answer time | 15.4 s |
| Slowest answer | 16.5 s |
| Pods | 1 the whole time |

From Grafana, during the test:

| | |
| --- | --- |
| Requests running | 4 |
| Requests waiting | 16 |
| Average wait | about 13 s |
| CPU used | about 0.01 cores at most |

- **Most of the time is waiting:** about 13 seconds in line, then about 3 seconds to get the answer.
- **The CPU looks quiet:** the pod asked for 0.1 cores and used about 10% of that, while 16 users waited.

Raw output: [step4-no-scaling-194133.txt](../results/step4-no-scaling-194133.txt)

## Scale on CPU (step 5)

The same test, with an HPA that adds pods when the CPU goes over 50%.

| | |
| --- | --- |
| Questions answered | 128 (0 failed) |
| Average answer time | 15.4 s |
| Slowest answer | 16.4 s |
| Pods | 1 the whole time |

From Grafana and Prometheus, during the test:

| | |
| --- | --- |
| Requests running | 4 |
| Requests waiting | 16 |
| Average wait | about 13 s |
| CPU the HPA saw | 1% before the test, 12% at most (target: 50%) |
| Pods the HPA asked for | 1 |

- **Nothing got better:** the numbers are the same as with no scaling.
- **The HPA worked, but it looked at the wrong number:** 16 users were waiting, and it only saw a quiet CPU.

Raw output: [step5-cpu-194636.txt](../results/step5-cpu-194636.txt)

## Scale on requests (step 6)

The same test, with KEDA: 1 pod for every 4 requests (waiting + running).

| | |
| --- | --- |
| Questions answered | 426 (0 failed) |
| Average answer time | 4.3 s |
| Slowest answer | 16.3 s |
| Pods | 1 at the start, 6 at most |
| First new pod ready after | 7 s |

From Grafana and Prometheus, during the test:

| | |
| --- | --- |
| Requests waiting | 16 at the start, then 0 to 8 |
| Average wait | 3 to 5 s at the start, 0.7 s at the end |
| Pods KEDA asked for | 5, then 6 about 45 seconds later |

- **Much better:** 3.3 times more questions answered, and answers came 3.6 times faster on average.
- **Why 6 pods and not 5?** Prometheus reads each pod at a slightly different moment. A user who finishes on one pod and asks again on another can be counted twice. It once counted 24 requests from 20 users, and 24 / 4 = 6.
- **The slowest answer didn't get better:** for their first question, 16 users were already in line on the first pod, and new pods can't help them.
- **Why was the average so much better, then?** Users are stuck only once. For every next question, the Service picks any pod, old or new, so most of them are fast.
- **Some users still waited while other pods had room:** a plain Service picks a pod at random. It doesn't look for a free one.

Raw output: [step6-requests-195354.txt](../results/step6-requests-195354.txt)

## Slow start (step 7)

The same as step 6, but every new pod needs 30 seconds to "load the model".

| | |
| --- | --- |
| Questions answered | 261 (0 failed) |
| Average answer time | 7.0 s |
| Slowest answer | 16.4 s |
| Pods | 1 at the start, 5 at most |
| First new pod ready after | 41 s |

From Grafana and Prometheus, during the test:

| | |
| --- | --- |
| Requests waiting | 16 until the new pods were ready, then 0 to 9 |
| Average wait | about 12 s before the new pods, about 2.5 s at the end |
| Pods KEDA asked for | 5, about 5 seconds after the start |

- **KEDA was fast, the pods were slow:** KEDA asked for 5 pods after about 5 seconds. The pods then needed about 35 seconds to start and load.
- **With a real model:** loading can take minutes, so real teams often keep a spare pod running or make loading faster.
- **The cost:** 165 fewer questions answered than in step 6 (39% less), and the average answer took 7.0 s instead of 4.3 s.
- **Still better than no scaling:** 2 times more questions answered than in step 4.

Raw output: [step7-slow-start-200119.txt](../results/step7-slow-start-200119.txt)

## Requests + router (step 8)

The same as step 6, but the llm-d router keeps the line, and KEDA counts the requests in the router.

| | |
| --- | --- |
| Questions answered | 528 (0 failed) |
| Average answer time | 3.5 s |
| Slowest answer | 10.4 s |
| Pods | 1 at the start, 5 at most |
| First new pod ready after | 9 s |

From Prometheus, during the test:

| | |
| --- | --- |
| Requests waiting in the router | 16 at the start, then 0 |
| Requests waiting in the pods | 0 the whole time |
| Requests KEDA counted | 20 the whole time |
| Pods KEDA asked for | 5 |

- **The best result of all the tests:** 24% more questions answered than in step 6.
- **The slowest answer got better for the first time:** 10.4 s instead of 16.3 s. The users in line waited in the router, so the new pods could take them right away.
- **No line after the new pods were ready:** the router always finds the free place. In step 6, some users still waited while other pods had room.
- **5 pods and not 6:** the router counts every request once, so KEDA always saw 20.

Raw output: [step8-router-201903.txt](../results/step8-router-201903.txt)

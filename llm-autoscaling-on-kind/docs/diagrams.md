# Diagrams

## 1. The big picture

**The way of a question (1 to 4):** it arrives at Envoy. Envoy asks the EPP which pod to use. If all pods are full, the question waits in line in the EPP. When a pod has a free place, Envoy sends it there.

**The number of pods (5 to 7):** Prometheus reads how many requests there are. KEDA divides them by 4 and tells the HPA how many pods we need. Grafana only draws the numbers for you.

In steps 4 to 7 the router isn't there yet: a plain Service stands in its place, and the line is inside the pods.

![How the number of pods changes](images/big-picture.svg)

## 2. One pod, 20 users (step 4)

A pod answers 4 requests at a time (`--max-num-seqs=4`). The other 16 wait in line, inside the pod. A user spends most of the time waiting.

![One pod, 20 users](images/one-pod.svg)

## 3. CPU vs requests (steps 5 and 6)

The HPA only looks at the CPU. It saw 12% at most, so it added no pods. KEDA counts the requests, so it sees the line.

![What each scaler looks at](images/cpu-vs-requests.svg)

## 4. How KEDA counts the pods (steps 6 to 8)

KEDA counts the requests, divides by 4, rounds up, and stays between 1 and 6 pods.

![How KEDA counts the pods](images/how-many-pods.svg)

## 5. Slow start (steps 6 and 7)

A new pod gets no requests until its model is loaded, so users keep waiting. The times are from our tests.

![Why a slow start hurts](images/slow-start.svg)

## 6. Where the line is (steps 6 and 8)

With a plain Service:

- **First question:** there is only one pod, so all 20 users wait in its line. New pods can't help them.
- **Next questions:** the Service picks any pod, old or new, at random. So most of them are fast.

With the router, the line is in front of all the pods, so the new pods can take the next users right away.

![Where the line is](images/router-line.svg)

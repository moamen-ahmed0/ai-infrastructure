# Diagrams

## 1. The big picture

Users send requests to the model servers. Prometheus reads how many requests each pod has, and KEDA uses that number to add or remove pods. Grafana only draws the numbers for you.

![How the number of pods changes](images/big-picture.svg)

## 2. One pod, 20 users (step 4)

A pod answers 4 requests at a time (`--max-num-seqs=4`). The other 16 wait in line, inside the pod.

![One pod, 20 users](images/one-pod.svg)

## 3. CPU vs requests (steps 5 and 6)

The HPA only looks at the CPU. KEDA counts the requests, so it sees the line. How busy does the CPU get? That's what you find out in step 5.

![What each scaler looks at](images/cpu-vs-requests.svg)

## 4. How KEDA counts the pods (step 6)

![How KEDA counts the pods](images/how-many-pods.svg)

## 5. Slow start (step 7)

A new pod gets no requests until its model is loaded, so users keep waiting. The times are an example, not a result.

![Why a slow start hurts](images/slow-start.svg)

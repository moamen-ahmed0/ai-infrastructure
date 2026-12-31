# Steps

Start Docker Desktop, and run everything from the `llm-autoscaling-on-kind` folder.

Pictures: [Diagrams](diagrams.md) · New words: [New knowledge](knowledge.md)

## 1. Create the cluster

**Purpose:** a Kubernetes cluster on your Mac.

```bash
kind create cluster --name llm-autoscaling
kubectl create namespace llm-autoscaling
kubectl config set-context --current --namespace=llm-autoscaling
```

## 2. Start one model server

**Purpose:** one fake LLM server that answers 4 requests at a time.

```bash
kubectl apply -f k8s/model-server.yaml
kubectl rollout status deployment model-server
```

**You should see:** `successfully rolled out`

## 3. Install Prometheus and Grafana

**Purpose:** see what happens inside, in charts.

```bash
helm install monitoring kube-prometheus-stack \
  --repo https://prometheus-community.github.io/helm-charts --version 96.14.0 \
  -n monitoring --create-namespace -f k8s/monitoring-values.yaml
kubectl apply -f k8s/pod-monitor.yaml
kubectl apply -f k8s/dashboard.yaml
kubectl get pods -n monitoring -w   # when all are Running, press Ctrl+C
```

Open Grafana. Run this in a second terminal and leave it open:

```bash
kubectl port-forward -n monitoring svc/monitoring-grafana 3000:80
```

Go to http://localhost:3000/d/llm-autoscaling (user `admin`, password `admin`). The dashboard is already there, made from [k8s/dashboard.yaml](../k8s/dashboard.yaml), with these panels:

| Panel | Query |
| --- | --- |
| Requests waiting | `sum(vllm:num_requests_waiting)` |
| Requests running | `sum(vllm:num_requests_running)` |
| Pods ready | `kube_deployment_status_replicas_ready{deployment="model-server"}` |
| CPU used | `sum(rate(container_cpu_usage_seconds_total{namespace="llm-autoscaling",container="model-server"}[2m]))` |
| Average wait | `sum(rate(vllm:time_to_first_token_seconds_sum[1m])) / sum(rate(vllm:time_to_first_token_seconds_count[1m]))` |

**You should see:** 1 pod ready, 0 waiting, 0 running. Average wait is empty until the first test.

## 4. Test with no scaling

**Purpose:** see how long 20 users wait with only one pod.

```bash
scripts/load.sh step4-no-scaling
```

**You should see:** 4 running, 16 waiting, still 1 pod.

After every test, write the numbers in the README table.

## 5. Scale on CPU

**Purpose:** try the usual Kubernetes way.

```bash
# kind needs this to read the CPU
helm install metrics-server metrics-server \
  --repo https://kubernetes-sigs.github.io/metrics-server/ --version 3.14.0 \
  -n kube-system --set 'args={--kubelet-insecure-tls}'

kubectl apply -f k8s/scale-on-cpu.yaml
kubectl get hpa   # repeat until TARGETS shows a number, not <unknown>

scripts/load.sh step5-cpu
```

**You should see:** 16 still waiting and no new pod, because the CPU stays low.

## 6. Scale on requests

**Purpose:** let KEDA count the requests: 1 pod for every 4.

```bash
# stop scaling on CPU
kubectl delete -f k8s/scale-on-cpu.yaml

helm install keda keda --repo https://kedacore.github.io/charts --version 2.21.2 \
  -n keda --create-namespace --wait
kubectl apply -f k8s/scale-on-requests.yaml
kubectl get scaledobject   # repeat until READY is True

scripts/load.sh step6-requests
```

**You should see:** 1 pod becomes 5, and the line gets much shorter. About a minute after the test, it goes back to 1.

## 7. Slow start

**Purpose:** a real model takes time to load. Make new pods wait 30 seconds, and see what users feel.

```bash
kubectl get deployment model-server   # repeat until there is only 1 pod

kubectl patch deployment model-server --type json \
  -p '[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--startup-duration=30s"}]'
kubectl rollout status deployment model-server

scripts/load.sh step7-slow-start
```

**You should see:** 5 pods again, but the first new one is ready about 30 seconds later, so users wait longer than in step 6.

## 8. Compare

**Purpose:** look at your README table and answer:

- Why did CPU scaling add no pods?
- How much faster was scaling on requests?
- How much did the slow start cost?

## 9. Clean up

**Purpose:** remove everything.

```bash
kind delete cluster --name llm-autoscaling
```

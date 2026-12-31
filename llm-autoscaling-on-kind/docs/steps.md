# Steps

Start Docker Desktop. Run everything from the `llm-autoscaling-on-kind` folder.

Help: [Diagrams](diagrams.md) · [New knowledge](knowledge.md)

## 1. Create the cluster

**Purpose:** a Kubernetes cluster on your Mac.

```bash
kind create cluster --name llm-autoscaling
kubectl create namespace llm-autoscaling
kubectl config set-context --current --namespace=llm-autoscaling
```

## 2. Start one model server

**Purpose:** one fake LLM server. It answers 4 requests at a time.

```bash
kubectl apply -f k8s/model-server.yaml
kubectl rollout status deployment model-server
```

## 3. Install Prometheus and Grafana

**Purpose:** see what happens, in charts.

```bash
helm install monitoring kube-prometheus-stack \
  --repo https://prometheus-community.github.io/helm-charts --version 96.14.0 \
  -n monitoring --create-namespace -f k8s/monitoring-values.yaml
kubectl apply -f k8s/pod-monitor.yaml
kubectl apply -f k8s/dashboard.yaml
kubectl get pods -n monitoring -w   # when all are Running, press Ctrl+C
```

In a second terminal, and leave it open:

```bash
kubectl port-forward -n monitoring svc/monitoring-grafana 3000:80
```

Open http://localhost:3000/d/llm-autoscaling (user `admin`, password `admin`).

**You should see:** 5 charts: requests waiting, requests running, pods ready, CPU used and average wait. The last one is empty until the first test.

## 4. Test with no scaling

**Purpose:** 20 users, only one pod.

```bash
scripts/load.sh step4-no-scaling
```

**You should see:** 4 running, 16 waiting, still 1 pod.

After every test, write the numbers in the README table.

## 5. Scale on CPU

**Purpose:** try the usual Kubernetes way.

```bash
# lets Kubernetes read the CPU
helm install metrics-server metrics-server \
  --repo https://kubernetes-sigs.github.io/metrics-server/ --version 3.14.0 \
  -n kube-system --set 'args={--kubelet-insecure-tls}'

# scale on CPU
kubectl apply -f k8s/scale-on-cpu.yaml
kubectl get hpa   # repeat until TARGETS shows a number

# test
scripts/load.sh step5-cpu
```

**You should see:** still 16 waiting and 1 pod, because the CPU stays low.

## 6. Scale on requests

**Purpose:** KEDA counts the requests and wants 1 pod for every 4.

```bash
# stop scaling on CPU
kubectl delete -f k8s/scale-on-cpu.yaml

# install KEDA
helm install keda keda --repo https://kedacore.github.io/charts --version 2.21.2 \
  -n keda --create-namespace --wait

# scale on requests
kubectl apply -f k8s/scale-on-requests.yaml
kubectl get scaledobject   # repeat until READY is True

# test
scripts/load.sh step6-requests
```

**You should see:** 5 or 6 pods, and a much shorter line. About a minute after the test, it's 1 pod again.

## 7. Slow start

**Purpose:** a real model takes time to load, so make new pods wait 30 seconds.

```bash
kubectl get deployment model-server   # repeat until there is only 1 pod

# add the 30 seconds (run it only once)
kubectl patch deployment model-server --type json \
  -p '[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--startup-duration=30s"}]'
kubectl rollout status deployment model-server

# test
scripts/load.sh step7-slow-start
```

**You should see:** 5 or 6 pods again, but they are ready later, so users wait longer.

**The lesson:** KEDA wasn't slow. It asked for 5 pods after about 5 seconds, but the pods needed about 35 seconds to start and load. A real model can take minutes, so real teams often keep a spare pod running or make loading faster.

## 8. Put the llm-d router in front

**Purpose:** help the users who are already in line. They wait in the router, and it sends each one to a pod with a free place.

```bash
# back to a fast start
kubectl apply -f k8s/model-server.yaml
kubectl rollout status deployment model-server

# install the router
kubectl apply -f https://github.com/kubernetes-sigs/gateway-api-inference-extension/releases/download/v1.6.2/v1-manifests.yaml
helm install router oci://ghcr.io/llm-d/charts/llm-d-router-standalone --version v1.1.0 \
  -f k8s/router-values.yaml
kubectl rollout status deployment router-epp

# scale on the router's numbers
kubectl delete -f k8s/scale-on-requests.yaml
kubectl apply -f k8s/scale-on-router.yaml
kubectl get scaledobject   # repeat until READY is True

# test
scripts/load.sh step8-router router
```

**You should see:** the line is in the router, not in the pods. Compare the slowest answer with step 6.

## 9. Compare

**Purpose:** look at your README table and answer:

- Why did CPU scaling add no pods?
- How much faster was scaling on requests?
- How much did the slow start cost?
- Did the router help the users who were already in line?

## 10. Clean up

**Purpose:** remove everything.

```bash
kind delete cluster --name llm-autoscaling
```

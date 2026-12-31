# Steps

Run everything from the `llm-d-on-kind` folder.

## Setup

**Purpose:** get the files llm-d needs, and save the names and versions that every step uses, so you don't type them each time.

Docker Desktop must be running.

```bash
# llm-d's guide files (cloned outside this repo)
git clone https://github.com/llm-d/llm-d.git ~/Desktop/projects/llm-d

# Settings for every step: run this in every new terminal
source scripts/env.sh
```

## 1. Create the cluster

**Purpose:** a Kubernetes cluster on your Mac (kind = Kubernetes in Docker).

```bash
kind create cluster --name llm-d
kubectl get nodes
```

## 2. Install the router

**Purpose:** install the Inference Extension CRDs and the llm-d router (EPP + Envoy).

```bash
kubectl apply -f https://github.com/kubernetes-sigs/gateway-api-inference-extension/${GAIE_URL}/v1-manifests.yaml
kubectl create namespace ${NAMESPACE}

helm install ${GUIDE_NAME} ${ROUTER_STANDALONE_CHART} \
  -f ${ROUTER_BASE_VALUES} -f ${ROUTER_VALUES} -f ${SIM_VALUES} \
  -n ${NAMESPACE} --version ${ROUTER_CHART_VERSION}
```

## 3. Start the model servers

**Purpose:** 2 pods running the vLLM simulator.

```bash
kubectl apply -n ${NAMESPACE} -k ${REPO_ROOT}/guides/${GUIDE_NAME}/modelserver/${ACCELERATOR_TYPE}/${MODEL_SERVER}/${INFRA_PROVIDER}/
kubectl get pods -n ${NAMESPACE}
```

## 4. Send a request

**Purpose:** check the whole path works: router → model server.

```bash
kubectl run curl-test --rm -i --restart=Never --image=${CURL_TEST_IMAGE} -n ${NAMESPACE} \
  --env="IP=$(kubectl get service ${GUIDE_NAME}-epp -n ${NAMESPACE} -o jsonpath='{.spec.clusterIP}')" --env="MODEL=${MODEL}" \
  -- /bin/sh -c 'curl -sS -X POST "http://${IP}/v1/completions" -H "Content-Type: application/json" -d "{\"model\": \"${MODEL}\", \"prompt\": \"How are you today?\"}"'
```

## 5. llm-d router vs plain Service

**Purpose:** send 10 requests with the same long beginning through each, and see which pods get them.

```bash
# through the llm-d router
scripts/prefix-test.sh router
scripts/pod-stats.sh

# restart the model servers, so counters and caches start from zero
kubectl rollout restart deployment ${DEPLOYMENT} -n ${NAMESPACE}
kubectl rollout status deployment ${DEPLOYMENT} -n ${NAMESPACE}

# through a plain Kubernetes Service
kubectl expose deployment ${DEPLOYMENT} -n ${NAMESPACE} --name plain-service --port 8000
scripts/prefix-test.sh service
scripts/pod-stats.sh
```

## 6. Many chats

**Purpose:** 10 users chat at the same time, 5 questions each, like in project 1. See if each chat stays on the pod that has its cache.

`plain-service` from step 5 must exist. No restart needed: every run uses new chats.

```bash
# through the llm-d router
scripts/loadtest.sh router

# through the plain Kubernetes Service
scripts/loadtest.sh service
```

Each run prints a summary and saves one row per request in `results/`.

## 7. One very long question

**Purpose:** keep one pod busy with a very long question, and see if the router sends the other chats to the free pod.

`plain-service` from step 5 must exist. User 1 sends the long question, then 9 users start chatting while a pod is still reading it.

```bash
# through the llm-d router
scripts/loadtest.sh router --heavy

# through the plain Kubernetes Service
scripts/loadtest.sh service --heavy
```

Look at `to the busy pod`: lower is better.

In project 1 the long part was the **answer**. Here it's the **question**, because this router only counts the text a pod still has to read. It doesn't count long answers.

## 8. Clean up

**Purpose:** remove everything.

```bash
kind delete cluster --name llm-d
```

# Steps

Run everything from the `vllm-on-eks` folder.

Help: [Diagrams](diagrams.md) · [New knowledge](knowledge.md)

**What it costs:** about $0.40 per hour, so about $1 to $2 in total. Plan about 3 hours for steps 3 to 11, and do them on the same day: the clock starts at step 3 and stops at step 11. Prices change: check [EC2 Spot](https://aws.amazon.com/ec2/spot/pricing/) (`g4dn.xlarge`, US East) and [EKS](https://aws.amazon.com/eks/pricing/) first.

**What you need:** an AWS account, and aws, eksctl, kubectl and uv. An old eksctl doesn't know the new Kubernetes versions, so update it:

```bash
brew upgrade eksctl
eksctl version               # 0.234 or newer
aws sts get-caller-identity  # are you logged in?
```

## 1. Ask AWS for a GPU (do this days before)

**Purpose:** AWS limits how many GPU machines you can rent. For a new account, the limit is often 0. Asking is free, but the answer can take days.

We use a **Spot** machine: about half the price, but AWS can take it back.

```bash
# your limit now, in vCPUs. One g4dn.xlarge has 4
aws service-quotas get-service-quota --region us-east-1 \
  --service-code ec2 --quota-code L-3819A6DF --query 'Quota.[QuotaName, Value]'

# less than 4? ask for 4 (1 machine)
aws service-quotas request-service-quota-increase --region us-east-1 \
  --service-code ec2 --quota-code L-3819A6DF --desired-value 4

# what did they say?
aws service-quotas list-requested-service-quota-change-history-by-quota --region us-east-1 \
  --service-code ec2 --quota-code L-3819A6DF --query 'RequestedQuotas[].[DesiredValue, Status]'
```

**You should see:** the name `All G and VT Spot Instance Requests`. Go on when the limit is 4 or more.

**No Spot machine free later, in step 3?** Use the normal price (about $0.65 per hour in total): ask for the limit `L-DB2E81BA` in the same way, and delete the line `spot: true` in `eks/cluster.yaml`.

## 2. Set a budget alert

**Purpose:** get an email if it costs more than you want.

```bash
scripts/budget.sh you@example.com   # your email
```

**Careful:** it only warns you, and the email can come hours late. It doesn't stop anything. Only step 11 stops the cost.

## 3. Create the cluster

**Purpose:** a Kubernetes cluster on AWS, with one GPU machine. **From here, it costs money.**

```bash
eksctl create cluster -f eks/cluster.yaml   # about 15 to 20 minutes
kubectl create namespace vllm
kubectl config set-context --current --namespace=vllm
```

Set an alarm on your phone now: "delete the cluster".

## 4. Check the GPU

**Purpose:** see if Kubernetes knows about the GPU. eksctl installed the NVIDIA device plugin for that.

```bash
kubectl get nodes -o custom-columns='MACHINE:.metadata.name,GPUS:.status.allocatable.nvidia\.com/gpu'
```

**You should see:** 1 machine with 1 GPU. If it says `<none>`, wait a minute and try again.

## 5. Start vLLM, and measure the loading time

**Purpose:** start a real model, and see how long it takes. The simulator needed only a few seconds.

```bash
kubectl apply -f k8s/model-server.yaml
kubectl rollout status deployment model-server --timeout=30m
uv run scripts/startup_time.py step5-first-start
```

Look inside:

```bash
# how long the loading took, and how much room is left for the KV cache
kubectl logs deployment/model-server | grep -E "weights took|KV cache size|Maximum concurrency"

# the GPU memory
kubectl exec deployment/model-server -- nvidia-smi
```

**You should see:** several minutes in total, and about 14 of the 16 GB of GPU memory in use.

After every test, write the numbers in the README tables.

## 6. Ask a question

**Purpose:** a real answer this time, not a ready-made sentence.

In a second terminal:

```bash
kubectl port-forward svc/model-server 8000:8000
```

In the first one:

```bash
curl -s http://localhost:8000/v1/chat/completions -H "Content-Type: application/json" -d '{
  "model": "Qwen/Qwen3-1.7B",
  "messages": [{"role": "user", "content": "What is a pod in Kubernetes? Answer in two sentences."}],
  "max_tokens": 200,
  "chat_template_kwargs": {"enable_thinking": false}
}' | jq -r '.choices[0].message.content'
```

Then stop the port-forward (Ctrl+C).

## 7. Load test: 4 at a time

**Purpose:** the same test as in the [autoscaling project](../../llm-autoscaling-on-kind/docs/steps.md#4-test-with-no-scaling): 20 users, one pod, 4 requests at a time.

In the second terminal, watch the line:

```bash
kubectl logs -f deployment/model-server --tail=0 | grep --line-buffered "Running:"
```

In the first one:

```bash
scripts/load.sh step7-4-at-a-time
```

**You should see:** 4 running and 16 waiting, like in the simulator. But are the times the same?

## 8. Load test: 32 at a time

**Purpose:** a real GPU can answer many users at once (batching). So let all 20 in.

```bash
# change 4 to 32. The pod starts again
kubectl patch deployment model-server --type json \
  -p '[{"op":"replace","path":"/spec/template/spec/containers/0/args/1","value":"--max-num-seqs=32"}]'
kubectl rollout status deployment model-server --timeout=30m

# the image and the model are already on the machine. Is it faster now?
uv run scripts/startup_time.py step8-same-machine

# start "kubectl logs -f ..." again in the second terminal, then:
scripts/load.sh step8-32-at-a-time
```

**You should see:** nobody waits, and many more questions answered. Each user gets the words a little slower, because they share the GPU. Look at `GPU KV cache usage` too: short questions need very little.

## 9. Lose the machine, and get a new one

**Purpose:** AWS can take a Spot machine back at any time. So we delete ours, and see how long it takes until a new one answers. We never pay for two.

```bash
# the ID of our machine (only the one of this cluster)
ID=$(aws ec2 describe-instances --region us-east-1 \
  --filters Name=tag:eks:cluster-name,Values=vllm Name=instance-state-name,Values=running \
  --query 'Reservations[].Instances[].InstanceId' --output text)
echo $ID

# delete the machine. AWS sees that one is missing, and starts a new one
aws ec2 terminate-instances --region us-east-1 --instance-ids $ID

# wait for a new model-server pod: Pending, then Running, then READY 1/1. Then press Ctrl+C
kubectl get pods -w

uv run scripts/startup_time.py step9-new-machine
```

**You should see:** the slowest start of the three: first the machine, then the image, then the model. Nobody gets an answer during that time, because there is only one pod.

Here, AWS replaced a lost machine. To add machines when more users come, a real cluster uses [Karpenter](knowledge.md#a-new-machine-when-you-need-one).

Finished? Go to step 11 now, and do step 10 after it.

## 10. Compare with the simulator

**Purpose:** look at your README tables and answer:

- Were the simulator's numbers close to the real ones?
- How many more questions did we answer with 32 at a time?
- What takes the most time when a new pod starts?
- If users come suddenly, is it fast enough to add a machine?

## 11. Delete everything

**Purpose:** stop the cost. Do it on the same day.

```bash
eksctl delete cluster -f eks/cluster.yaml --disable-nodegroup-eviction --wait   # about 10 to 15 minutes
```

Check that nothing is left:

```bash
# no cluster "vllm"
eksctl get cluster --region us-east-1

# no g4dn.xlarge (an empty answer is good)
aws ec2 describe-instances --region us-east-1 \
  --filters Name=instance-type,Values=g4dn.xlarge Name=instance-state-name,Values=pending,running,stopping,stopped \
  --query 'Reservations[].Instances[].[InstanceId, State.Name]' --output text

# no forgotten disks from this project (an empty answer is good)
aws ec2 describe-volumes --region us-east-1 --filters Name=status,Values=available \
  --query 'Volumes[].[VolumeId, Size]' --output text
```

Tomorrow, look at [Billing](https://console.aws.amazon.com/billing/home) in the AWS console. The cost should not grow anymore.

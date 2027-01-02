# New knowledge

New tools and ideas in this project, in simple words.

Explained in other projects: [KV cache, prefill and decode](../../cache-aware-router/docs/knowledge.md#llamacpp) · [cold start](../../llm-autoscaling-on-kind/docs/knowledge.md#cold-start) · [Pending pods](../../mcp-server-on-kind/docs/knowledge.md#events-and-pending-pods)

## EKS and eksctl

**EKS** is Kubernetes on AWS. With kind, everything runs on your Mac. With EKS, AWS runs Kubernetes for you, and you rent the machines.

- **Control plane:** the brain of Kubernetes. AWS runs it, for $0.10 per hour.
- **Node:** one rented machine. Your pods run there.
- **Node group:** a group of machines of the same kind. Ours has 1. If it disappears, AWS starts a new one.
- **eksctl:** a tool that makes all of this from one file, `eks/cluster.yaml`. Like `kind create cluster`, but for AWS.

Our machine is a **`g4dn.xlarge`**: 4 vCPUs, 16 GB of memory, and one NVIDIA T4 GPU with 16 GB of its own memory. It's an older GPU, but a cheap one.

**Quota:** a limit from AWS on how much you can rent. For GPUs it counts vCPUs, so our machine needs 4.

**Spot:** machines that AWS doesn't need right now, for about half the price. AWS can take yours back, with a warning 2 minutes before. Good for tests, not for users who are waiting.

## GPUs in Kubernetes

Kubernetes only knows CPU and memory. It doesn't see a GPU by itself.

- **Driver:** lets the machine use the GPU. It's already in the AWS image for GPU machines.
- **NVIDIA device plugin:** a small pod on every GPU machine. It tells Kubernetes: "here is 1 GPU". eksctl installs it.
- **In our pod:** `nvidia.com/gpu: 1` means "give me one whole GPU". No free GPU? The pod stays Pending.

One pod uses the whole GPU. So on one machine, the old pod must stop before a new one can start (`strategy: Recreate`).

## vLLM

A program that runs AI models on big GPUs and gives them an HTTP API. Our simulator copied this API, so the same test works with both.

Like llama.cpp from the first project, but made for many users at the same time.

Our settings:

- `Qwen/Qwen3-1.7B`: the model. It has 1.7 billion numbers (**weights**). vLLM downloads it from **Hugging Face**, a website for models.
- `--max-num-seqs`: how many requests it answers at the same time. The rest wait in line.
- `--max-model-len`: the longest chat, in tokens.
- `--dtype=half`: save each number in 2 bytes. The T4 is older and doesn't know the newer kind (`bfloat16`) that the model comes in.
- `--gpu-memory-utilization`: how much of the GPU memory it can use.

## GPU memory

It decides **which model fits**. Like a desk: the book (the model) must fit on it, and you still need room for your notes (the KV cache).

- **The weights:** 1.7 billion numbers × 2 bytes = about 3.5 GB. They always stay there.
- **The KV cache:** the notes of every chat. vLLM takes the memory that is left, here about 9 GB.
- **How many tokens is that?** Each token needs 112 KB with this model, so 9 GB is about 80,000 tokens. That's a lot of short chats, but only 9 or 10 very long ones (8,192 tokens).
- **The memory is full?** New requests wait in line.

Our numbers are estimates. vLLM writes the real one in its logs: `KV cache size`.

## Batching

The GPU writes one token for **many users at the same time**, instead of one user after another.

Like a bus: with 4 people or with 30, the trip takes almost the same time. So don't drive with empty seats.

- **Why it works:** for every token, the GPU must read all the weights. It can use them for all the users at once.
- **Continuous batching:** when one answer is finished, the next user gets in right away. Nobody waits for the whole group.
- **The price:** with more users, each one gets the words a little slower.
- **The limit:** the KV cache. Every user needs room for their notes.

The simulator with 4 at a time didn't show this. Step 8 does.

## Speed numbers

- **Time to first token (TTFT):** how long until the first word. The wait in line counts too.
- **Tokens per second, for one user:** how fast the words come. People read about 5 per second.
- **Tokens per second, all users together (throughput):** how much work the GPU does. This decides the cost per answer.

More users at a time = better throughput, but fewer tokens per second for each user.

## The parts of a real cold start

1. **Wait for a machine:** AWS has to start one. Only if there is no free GPU.
2. **Get the image:** the vLLM image is about 10 GB.
3. **Load the model:** download 4 GB, copy it to the GPU, and warm up.

If the image and the model are already on the machine, parts 1 and 2 are almost gone, and part 3 is shorter. That's why our pod saves the model in a folder **on the machine** (`hostPath`), not in the pod.

## A new machine when you need one

KEDA and the HPA add **pods**. But a pod without a free GPU stays Pending, so something must add **machines** too:

- **Karpenter:** sees a Pending pod, rents a machine that fits, and gives it back when it's empty.
- **Cluster Autoscaler:** the older way. It makes a node group bigger or smaller.

We don't add machines, to keep the cost low. In step 9 we delete our machine, and AWS replaces it. The new pod waits for the same three things: machine, image, model.

## Cost safety

In the cloud, you pay until you **delete**, not until you stop using it.

- **What costs money here:** the GPU machine (about $0.27 per hour with Spot), EKS ($0.10), and a little for the disk and the internet address.
- **AWS Budgets:** sends an email when you spend too much. It can come hours late, and it stops nothing.
- **Delete, then check:** look for the cluster, the machines and the disks.

## Summary

- **Kubernetes needs the device plugin** to see a GPU, and a pod takes a whole GPU for itself.
- **GPU memory** decides which model fits. What is left is for the KV cache, and **batching** uses it to answer many users at once.
- **A real start takes minutes:** machine, image, model. And you pay **until you delete**.

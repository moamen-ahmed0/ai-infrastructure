# Diagrams

## 1. The big picture

Requests go to the llm-d router: Envoy receives them and asks the EPP which model server pod to use. For comparison, a plain Kubernetes Service sends to the same pods without asking anyone.

```mermaid
flowchart LR
    C["Test pod<br/>(curl)"] --> E
    subgraph R["llm-d router pod"]
        E["Envoy<br/>front door"] <--> P["EPP<br/>endpoint picker<br/>(the brain)"]
    end
    E --> M1["Model server 1<br/>vLLM simulator"]
    E --> M2["Model server 2<br/>vLLM simulator"]
    C -. "to compare" .-> S["plain-service<br/>Kubernetes Service"]
    S -.-> M1
    S -.-> M2
```

## 2. How the EPP picks a pod

First keep the pods that probably have the start of the prompt in their cache, unless they're too busy. Then pick the one with the least work.

```mermaid
flowchart TD
    Q["Request"] --> F{"Prefix-cache affinity filter:<br/>which pods probably have<br/>the start of this prompt?"}
    F -- "found, not too busy" --> K["Keep only those pods"]
    F -- "none found, or too busy<br/>(saturation override)" --> A["Keep all pods"]
    K --> S["Token-load scorer:<br/>pick the pod with the<br/>least prefill work"]
    A --> S
    S --> P["Send to that pod"]
```

## 3. What we expect in step 5

10 requests that start with the same long text:

```mermaid
flowchart LR
    subgraph A["llm-d router"]
        R1["10 requests"] --> P1["Pod 1<br/>✅ most requests<br/>reuses the cache"]
        R1 -.-> P2["Pod 2<br/>few or none"]
    end
    subgraph B["plain Service"]
        R2["10 requests"] --> Q1["Pod 1<br/>about half"]
        R2 --> Q2["Pod 2<br/>about half<br/>🟡 reads the long start again"]
    end
```

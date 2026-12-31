# Diagrams

## 1. The big picture

A request goes to Envoy, Envoy asks the EPP which pod to use, then Envoy sends it to that pod.

- **Envoy:** carries the request. It doesn't choose the pod.
- **EPP:** chooses the pod. Only the EPP knows each pod's cache and load.
- **InferencePool:** tells the EPP which pods it can choose from. It only knows their label and port, and requests don't go through it.
- **Plain Service** (to compare): sends to the same pods, but picks one at random. It doesn't know their cache or load.

![How a request finds its pod](images/big-picture.svg)

## 2. One request, step by step

Envoy carries the request, the EPP only chooses the pod (step 4).

![One request, step by step](images/one-request.svg)

## 3. How the EPP picks a pod

First keep the pods that probably have the start of the prompt in their cache, unless they're too busy. Then pick the one with the least work.

![How the EPP picks a pod](images/epp-picks.svg)

## 4. Same long beginning (step 5)

10 requests that start with the same long text:

![Same long beginning: router vs plain Service](images/same-beginning.svg)

## 5. Many chats (step 6)

10 users chat at the same time. Both sides split the requests 25 / 25, but only the router keeps each chat on one pod.

![Many chats: router vs plain Service](images/many-chats.svg)

## 6. One very long question (step 7)

One pod is busy reading a very long question while 9 users start chatting.

![One very long question: router vs plain Service](images/long-question.svg)

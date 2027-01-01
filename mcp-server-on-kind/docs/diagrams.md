# Diagrams

## 1. The big picture

You ask a question in Claude Code. It uses the tools of our MCP server, and the server asks Prometheus and Kubernetes. Everything on the left runs on your Mac, outside the cluster. (In step 10, the MCP server moves into the cluster: see picture 6.)

![The big picture](images/big-picture.svg)

## 2. The way of one question (steps 6 and 7)

The AI doesn't see the cluster. It only sees the text that the tools send back. It can use several tools, one after another, before it answers.

![The way of one question](images/one-question.svg)

## 3. Why it can't change anything (steps 4 and 9)

There are two locks: the server has no tool for changes, and Kubernetes refuses them. Your own terminal has admin access, so keep the AI away from it in this test.

![Two locks](images/two-locks.svg)

## 4. Why the line grows (step 7)

One pod answers 4 users at a time. The fifth user has to wait, and so does everyone after.

![Why the line grows](images/line-grows.svg)

## 5. The hidden problem (step 8)

We asked for 5 pods, but the new ones need a GPU, and the cluster has none. The number of waiting users looks the same as in step 7. Only the pods and the events show the real reason.

![The hidden problem](images/hidden-problem.svg)

## 6. On the Mac or in the cluster (step 10)

The 4 tools and the read-only user stay the same. What changes: who starts the server, how Claude Code talks to it, and where its token comes from.

![On the Mac or in the cluster](images/where-it-runs.svg)

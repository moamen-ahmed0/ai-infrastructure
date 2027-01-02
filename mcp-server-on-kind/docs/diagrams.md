# Diagrams

## 1. The big picture

You ask a question in Claude Code. It uses the tools of our MCP server, and the server asks Prometheus and Kubernetes. Everything on the left runs on your Mac, outside the cluster. (In step 10, the MCP server moves into the cluster: see picture 7.)

![The big picture](images/big-picture.svg)

## 2. The parts of MCP

- **MCP host:** the app you talk to. Here: Claude Code. The **model** (Claude) works inside it: it chooses a tool and writes the answer.
- **MCP client:** the part of the host that talks to one server.
- **MCP transport:** how the client and the server talk. stdio on your Mac (steps 5 to 9), Streamable HTTP in the cluster (step 10).
- **MCP server:** the program that offers the tools. Here: `server.py`.
- **MCP tools:** what the AI can ask for. Ours are 4, and they only look.
- **External systems:** where the server gets its answers. Here: Prometheus and Kubernetes. They are not part of MCP.

MCP servers can also offer **resources** (data to read) and **prompts** (ready questions). We don't use them.

![The parts of MCP](images/mcp-parts.svg)

## 3. The way of one question (steps 6 and 7)

The AI doesn't see the cluster. It only sees the text that the tools send back. It can use several tools, one after another, before it answers.

![The way of one question](images/one-question.svg)

## 4. Why it can't change anything (steps 4 and 9)

There are two locks: the server has no tool for changes, and Kubernetes refuses them. Your own terminal has admin access, so keep the AI away from it in this test.

![Two locks](images/two-locks.svg)

## 5. Why the line grows (step 7)

One pod answers 4 users at a time. The fifth user has to wait, and so does everyone after.

![Why the line grows](images/line-grows.svg)

## 6. The hidden problem (step 8)

We asked for 5 pods, but the new ones need a GPU, and the cluster has none. During an update, Kubernetes keeps most of the old pods running, so 4 old pods still answer and nobody waits. Only the pods and the events show the problem.

![The hidden problem](images/hidden-problem.svg)

## 7. On the Mac or in the cluster (step 10)

The 4 tools and the read-only user stay the same. What changes: who starts the server, how Claude Code talks to it, and where its token comes from.

![On the Mac or in the cluster](images/where-it-runs.svg)

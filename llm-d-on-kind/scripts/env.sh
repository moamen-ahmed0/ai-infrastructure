# Settings for every step (llm-d "optimized baseline" guide, simulator version).
# Use: source scripts/env.sh

export REPO_ROOT="$HOME/Desktop/projects/llm-d"   # your clone of github.com/llm-d/llm-d
export GUIDE_NAME=optimized-baseline
export NAMESPACE=llm-d-optimized-baseline
export ACCELERATOR_TYPE=sim       # vLLM simulator: no GPU
export MODEL_SERVER=vllm
export INFRA_PROVIDER=base
export MODEL=Qwen/Qwen3-32B       # the model the simulator pretends to be
export MONITORING=false
export ROUTER_BASE_VALUES="${REPO_ROOT}/guides/recipes/router/base.values.yaml"
export ROUTER_VALUES="${REPO_ROOT}/guides/${GUIDE_NAME}/router/${GUIDE_NAME}.values.yaml"
export SIM_VALUES="${REPO_ROOT}/guides/recipes/router/features/sim.values.yaml"   # small sizes for kind
export DEPLOYMENT=optimized-baseline-sim-vllm-decode   # the model server pods

# Versions, chart and image names from the llm-d repo
source "${REPO_ROOT}/guides/env.sh"

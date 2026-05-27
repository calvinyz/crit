#!/bin/bash
# Run a batch of RL training episodes with Harbor.
# Usage: ./train.sh [--n N] [--concurrent C] [extra harbor flags...]
#
#   --n N          Number of rollout episodes (default: 20)
#   --concurrent C Parallel episodes (default: 4)
#
# Requires:
#   harbor    — pip install harbor  (https://github.com/harbor-framework/harbor)
#   Docker    — running with the ui-design-rl image pre-built (see TRAINING.md)
#   .env      — GENERATOR_* and EVALUATOR_* set (copy from .env.example)

set -eo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -f "$SCRIPT_DIR/.env" ]; then
  set -a; source "$SCRIPT_DIR/.env"; set +a
fi

N_EPISODES=20
N_CONCURRENT=4
HARBOR_ARGS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --n)
      N_EPISODES="$2"
      shift 2
      ;;
    --concurrent)
      N_CONCURRENT="$2"
      shift 2
      ;;
    *)
      HARBOR_ARGS+=("$1")
      shift
      ;;
  esac
done

echo "Starting RL training: $N_EPISODES episodes, $N_CONCURRENT concurrent"
echo "Generator: ${GENERATOR_MODEL:-unset} @ ${GENERATOR_API_BASE:-anthropic native}"
echo ""

harbor run \
  --path "$SCRIPT_DIR" \
  --agent nop \
  --n-attempts "$N_EPISODES" \
  --n-concurrent "$N_CONCURRENT" \
  --no-delete \
  --yes \
  "${HARBOR_ARGS[@]+"${HARBOR_ARGS[@]}"}"

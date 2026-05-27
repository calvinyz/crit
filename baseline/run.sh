#!/bin/bash
# Run one UI design RL episode with Harbor.
# Usage: ./run.sh [--prompt 01|02|03|04|05] [extra harbor flags...]
#
# Requires:
#   harbor    — pip install harbor  (https://github.com/harbor-framework/harbor)
#   Docker    — running
#   Claude    — authenticated via `claude login`

set -eo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -f "$SCRIPT_DIR/.env" ]; then
  set -a; source "$SCRIPT_DIR/.env"; set +a
fi

# On macOS, pull credentials JSON from keychain so the container can auto-refresh
# access tokens mid-run.
if [[ "$(uname)" == "Darwin" ]]; then
  KEYCHAIN_JSON=$(security find-generic-password -s "Claude Code-credentials" -w 2>/dev/null || true)
  if [[ -n "$KEYCHAIN_JSON" ]]; then
    export CLAUDE_CREDENTIALS_JSON="$KEYCHAIN_JSON"
  fi
fi

PROMPT_NUM=""
HARBOR_ARGS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --prompt)
      PROMPT_NUM="$2"
      shift 2
      ;;
    *)
      HARBOR_ARGS+=("$1")
      shift
      ;;
  esac
done

export PROMPT_NUM="${PROMPT_NUM:-01}"

harbor run \
  --path "$SCRIPT_DIR" \
  --agent nop \
  --no-delete \
  --force-build \
  --yes \
  "${HARBOR_ARGS[@]+"${HARBOR_ARGS[@]}"}"

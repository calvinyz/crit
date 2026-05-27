#!/bin/bash
set -euo pipefail

PROMPT_FILE="/prompts/prompt_${PROMPT_NUM:-01}.md"
LOG_DIR="/logs/verifier"
WORK_DIR="/workspace/iterations"

mkdir -p $LOG_DIR $WORK_DIR

# ── Auth setup ─────────────────────────────────────────────────────────────
# Preferred: CLAUDE_CREDENTIALS_JSON (full JSON with refresh token).
# Write to .credentials.json and unset the bare token so the file takes precedence.
# Fallback: CLAUDE_CODE_OAUTH_TOKEN (bare access token, no auto-refresh).
if [[ -n "${CLAUDE_CREDENTIALS_JSON:-}" ]]; then
  CLAUDE_CONFIG_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
  mkdir -p "$CLAUDE_CONFIG_DIR"
  echo "$CLAUDE_CREDENTIALS_JSON" > "$CLAUDE_CONFIG_DIR/.credentials.json"
  unset CLAUDE_CODE_OAUTH_TOKEN
  echo "Auth: credentials file written (auto-refresh enabled)"
elif [[ -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" ]]; then
  echo "Auth: using CLAUDE_CODE_OAUTH_TOKEN (no auto-refresh)"
else
  echo "ERROR: no auth — set CLAUDE_CREDENTIALS_JSON or CLAUDE_CODE_OAUTH_TOKEN"
  exit 1
fi

echo "=== UI Design RL Episode ==="
echo "Prompt: $PROMPT_FILE"
echo "Started: $(date)"

# ── Auth probe ─────────────────────────────────────────────────────────────
echo ""
echo "--- Auth probe ---"
echo "CLAUDE_CODE_OAUTH_TOKEN set: ${CLAUDE_CODE_OAUTH_TOKEN:+yes}"
echo "ANTHROPIC_API_KEY set: ${ANTHROPIC_API_KEY:+yes} (should be unset)"
echo "claude version: $(claude --version 2>&1 || echo 'failed')"
AUTH_TEST=$(claude -p "Reply with the single word: ok" 2>&1)
echo "claude -p test: $AUTH_TEST"
if [[ "$AUTH_TEST" != *"ok"* ]]; then
  echo "ERROR: claude auth failed — aborting episode"
  exit 1
fi
echo "Auth OK"
echo ""

# Initialize scores file
echo '{"prompt": "'$PROMPT_FILE'", "iterations": []}' > $LOG_DIR/scores.json

PROMPT_TEXT=$(cat $PROMPT_FILE)
PREV_HTML=""
PREV_CRITIQUE=""

for ITER in 1 2 3; do
  echo ""
  echo "--- Iteration $ITER/3 ---"

  # ── Build generator input ──────────────────────────────────────────────────
  if [ $ITER -eq 1 ]; then
    GEN_INPUT="$PROMPT_TEXT"
  else
    GEN_INPUT="CLIENT BRIEF:
$PROMPT_TEXT

YOUR PREVIOUS SUBMISSION (iteration $((ITER-1))):
$(cat $WORK_DIR/v$((ITER-1)).html | head -200)

EVALUATOR CRITIQUE:
$(cat $WORK_DIR/critique_$((ITER-1)).txt)

Revise your submission based on this critique.
Be bold — make real changes, not superficial tweaks.
If the critique says your direction is wrong, pivot entirely.
Output only the raw HTML."
  fi

  # ── Generator call ─────────────────────────────────────────────────────────
  echo "Calling generator..."
  HTML_OUTPUT=$(claude \
    --model claude-sonnet-4-6 \
    --system-prompt "$(cat /evaluator/system_prompt.md)" \
    -p "$GEN_INPUT" 2>/dev/null)

  # Strip markdown fences if model adds them anyway
  HTML_CLEAN=$(echo "$HTML_OUTPUT" | sed '/^```/d')
  echo "$HTML_CLEAN" > $WORK_DIR/v${ITER}.html
  echo "Generator done. HTML size: $(wc -c < $WORK_DIR/v${ITER}.html) bytes"

  # ── Screenshot ────────────────────────────────────────────────────────────
  echo "Taking screenshot..."
  node /scripts/screenshot.js \
    $WORK_DIR/v${ITER}.html \
    $WORK_DIR/v${ITER}.png
  echo "Screenshot saved: $WORK_DIR/v${ITER}.png"

  # ── Evaluator ─────────────────────────────────────────────────────────────
  echo "Calling evaluator..."
  echo "$PROMPT_TEXT" > /tmp/current_prompt.txt
  CRITIQUE=$(python3 /scripts/evaluate.py \
    --html $WORK_DIR/v${ITER}.html \
    --screenshot $WORK_DIR/v${ITER}.png \
    --rubric /evaluator/rubric.md \
    --few-shots /evaluator/few_shot_examples \
    --iter $ITER \
    --prompt-file /tmp/current_prompt.txt)

  echo "$CRITIQUE" > $WORK_DIR/critique_${ITER}.txt
  echo "Evaluator done."

  # ── Update scores ──────────────────────────────────────────────────────────
  echo "$CRITIQUE" > /tmp/current_critique.json
  python3 /scripts/update_scores.py \
    --scores $LOG_DIR/scores.json \
    --critique-file /tmp/current_critique.json \
    --iter $ITER

  # Print iteration score for logging
  echo "Iteration $ITER scores:"
  echo "$CRITIQUE" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    for dim in ['design_quality','originality','craft','brief_adherence']:
        print(f'  {dim}: {data[dim][\"score\"]}/5')
except:
    print('  (could not parse scores)')
"

  PREV_HTML="$HTML_CLEAN"
  PREV_CRITIQUE="$CRITIQUE"
done

# ── Final reward ───────────────────────────────────────────────────────────
echo ""
echo "--- Computing final reward ---"
python3 /scripts/compute_reward.py \
  --scores $LOG_DIR/scores.json \
  --output $LOG_DIR/reward.txt

# ── Copy iteration artifacts to verifier log dir ───────────────────────────
cp $WORK_DIR/*.html $WORK_DIR/*.png $WORK_DIR/critique_*.txt $LOG_DIR/ 2>/dev/null || true

echo ""
echo "=== Episode Complete ==="
echo "Reward: $(cat $LOG_DIR/reward.txt)"
echo "Finished: $(date)"

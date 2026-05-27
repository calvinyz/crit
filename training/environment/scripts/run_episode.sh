#!/bin/bash
set -euo pipefail

PROMPT_NUM=$(ls /prompts/prompt_*.md | shuf -n1 | grep -oP '(?<=prompt_)\d+(?=\.md)')
PROMPT_FILE="/prompts/prompt_${PROMPT_NUM}.md"
LOG_DIR="/logs/verifier"
WORK_DIR="/workspace/iterations"
ROLLOUT_RAW="/tmp/rollout_raw.jsonl"

mkdir -p $LOG_DIR $WORK_DIR
rm -f $ROLLOUT_RAW

echo "=== UI Design RL Episode ==="
echo "Prompt: $PROMPT_FILE"
echo "Generator model: ${GENERATOR_MODEL:-claude-sonnet-4-6}"
echo "Generator endpoint: ${GENERATOR_API_BASE:-anthropic native}"
echo "Started: $(date)"

# ── Smoke-test generator ───────────────────────────────────────────────────
echo ""
echo "--- Generator probe ---"
echo "hello" > /tmp/_probe_user.txt
if python3 /scripts/generate.py \
    --system "Reply with the single word: ok" \
    --user /tmp/_probe_user.txt \
    --output /tmp/_probe_out.html 2>&1; then
  echo "Generator OK (model: ${GENERATOR_MODEL:-claude-sonnet-4-6})"
else
  echo "ERROR: generator call failed — check ANTHROPIC_API_KEY or GENERATOR_API_BASE"
  exit 1
fi
echo ""

# Initialize scores file
echo '{"prompt": "'$PROMPT_FILE'", "iterations": []}' > $LOG_DIR/scores.json

PROMPT_TEXT=$(cat $PROMPT_FILE)

for ITER in 1 2 3; do
  echo ""
  echo "--- Iteration $ITER/3 ---"

  # ── Build user message ─────────────────────────────────────────────────────
  if [ $ITER -eq 1 ]; then
    cat $PROMPT_FILE > /tmp/gen_input_${ITER}.txt
  else
    {
      echo "CLIENT BRIEF:"
      cat $PROMPT_FILE
      echo ""
      echo "YOUR PREVIOUS SUBMISSION (iteration $((ITER-1))):"
      head -200 $WORK_DIR/v$((ITER-1)).html
      echo ""
      echo "EVALUATOR CRITIQUE:"
      cat $WORK_DIR/critique_$((ITER-1)).txt
      echo ""
      echo "Revise your submission based on this critique."
      echo "Be bold — make real changes, not superficial tweaks."
      echo "If the critique says your direction is wrong, pivot entirely."
      echo "Output only the raw HTML."
    } > /tmp/gen_input_${ITER}.txt
  fi

  # ── Generator call (the model being trained) ───────────────────────────────
  echo "Calling generator..."
  python3 /scripts/generate.py \
    --system /evaluator/system_prompt.md \
    --user /tmp/gen_input_${ITER}.txt \
    --output $WORK_DIR/v${ITER}.html \
    --rollout $ROLLOUT_RAW 2>/dev/null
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
done

# ── Final reward + rollout export ──────────────────────────────────────────
echo ""
echo "--- Computing final reward ---"
python3 /scripts/compute_reward.py \
  --scores $LOG_DIR/scores.json \
  --output $LOG_DIR/reward.txt \
  --rollout-raw $ROLLOUT_RAW \
  --rollout-out $LOG_DIR/rollout.jsonl

echo ""
echo "=== Episode Complete ==="
echo "Reward:  $(cat $LOG_DIR/reward.txt)"
echo "Rollout: $LOG_DIR/rollout.jsonl ($(wc -l < $LOG_DIR/rollout.jsonl) turns)"
echo "Finished: $(date)"

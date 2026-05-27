#!/bin/bash
set -euo pipefail

# Harbor overrides CMD with `sleep infinity`, so the episode never auto-starts.
# The verifier (this script) runs inside the container via docker exec — so we
# run the episode here directly before checking results.
echo "Starting episode..."
bash /scripts/run_episode.sh || echo "WARNING: run_episode.sh exited with error $?"
echo "Episode complete."

PASS=0
TOTAL=0
LOG=""

check() {
  TOTAL=$((TOTAL+1))
  if eval "$2" 2>/dev/null; then
    PASS=$((PASS+1))
    LOG="$LOG $1:PASS"
  else
    LOG="$LOG $1:FAIL"
  fi
}

# Check episode completed
check "reward_exists" \
  "[ -f /logs/verifier/reward.txt ]"

check "reward_is_number" \
  "python3 -c \"v=float(open('/logs/verifier/reward.txt').read()); assert 0<=v<=1\""

check "scores_json_exists" \
  "[ -f /logs/verifier/scores.json ]"

check "three_iterations_logged" \
  "python3 -c \"
import json
data = json.load(open('/logs/verifier/scores.json'))
assert len(data['iterations']) == 3
\""

check "all_html_generated" \
  "[ -f /workspace/iterations/v1.html ] && \
   [ -f /workspace/iterations/v2.html ] && \
   [ -f /workspace/iterations/v3.html ]"

check "all_screenshots_generated" \
  "[ -f /workspace/iterations/v1.png ] && \
   [ -f /workspace/iterations/v2.png ] && \
   [ -f /workspace/iterations/v3.png ]"

check "all_critiques_generated" \
  "[ -f /workspace/iterations/critique_1.txt ] && \
   [ -f /workspace/iterations/critique_2.txt ] && \
   [ -f /workspace/iterations/critique_3.txt ]"

check "html_renders" \
  "[ \$(wc -c < /workspace/iterations/v3.html) -gt 1000 ]"

check "scores_have_required_dims" \
  "python3 -c \"
import json
data = json.load(open('/logs/verifier/scores.json'))
final = data['iterations'][-1]
for dim in ['design_quality','originality','craft','brief_adherence']:
    assert dim in final
    assert 1 <= final[dim]['score'] <= 5
\""

check "failure_modes_logged" \
  "python3 -c \"
import json
data = json.load(open('/logs/verifier/scores.json'))
for it in data['iterations']:
    assert 'failure_modes' in it
    assert isinstance(it['failure_modes'], list)
\""

echo "Verify: ($PASS/$TOTAL) |$LOG"

# Reward is written by compute_reward.py during the episode.
# Only write 0.0 fallback if the episode failed to produce a valid reward.
mkdir -p /logs/verifier
if ! python3 -c "v=float(open('/logs/verifier/reward.txt').read()); assert 0<=v<=1" 2>/dev/null; then
  echo "0.0000" > /logs/verifier/reward.txt
  echo "Episode failed — reward set to 0.0"
fi

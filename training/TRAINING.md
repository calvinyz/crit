# CRIT - Training Setup

**Critique-driven Reward for Iterative Training on UI Design**

An RL environment for training models to generate distinctive, non-generic UI designs through iterative self-improvement. The environment produces a scalar reward signal based on aesthetic quality, evaluated by a calibrated LLM judge.

---

## Architecture

```
Harbor (orchestrator)
└── Docker container (one per episode)
    ├── run_episode.sh          ← runs automatically via CMD
    │   ├── generate.py         ← GENERATOR MODEL (model being trained)
    │   ├── screenshot.js       ← Playwright → PNG
    │   └── evaluate.py         ← EVALUATOR (Claude Sonnet, fixed reward model)
    └── compute_reward.py       ← writes reward.txt + rollout.jsonl
```

**Two models, two roles:**

| Role | Model | Configurable |
|------|-------|-------------|
| Generator | Model being trained | Yes - swap via env vars |
| Evaluator | Claude Sonnet (reward model) | No - calibrated, fixed |

Each episode: 3 iterations of generate → screenshot → critique → revise. Final reward is a weighted score across design quality, originality, craft, and brief adherence, with a small bonus for consistent improvement.

---

## Prerequisites

- [Harbor](https://github.com/harbor-framework/harbor) installed (`pip install harbor`)
- Docker running
- API access to two models - generator and evaluator (can be the same endpoint)

---

## Step 1 - Build the Docker image

Do this once before running episodes. Chromium + Playwright makes the image ~2GB; building per-episode wastes time.

```bash
cd crit/training/environment
docker build -t ui-design-rl .
```

Harbor will reuse this image (no `--force-build` in `train.sh` by default).

---

## Step 2 - Configure the generator

Copy `.env.example` to `.env` and fill in your models:

```bash
cp .env.example .env
```

```
# Model being trained (generator)
GENERATOR_MODEL=your-model-name
GENERATOR_API_BASE=http://localhost:8000/v1
GENERATOR_API_KEY=

# Reward model (evaluator) - fixed, not trained
EVALUATOR_MODEL=claude-sonnet-4-6
EVALUATOR_API_BASE=https://api.anthropic.com/v1
EVALUATOR_API_KEY=sk-ant-...
```

Both accept any OpenAI-compatible endpoint - vLLM, Together, Fireworks, Anthropic, OpenAI, etc. Generator and evaluator can point at completely different servers.

**For vLLM generator**, start your server first:

```bash
vllm serve your-model-name \
  --port 8000 \
  --tensor-parallel-size 1
```

---

## Step 3 - Run a training batch

```bash
cd crit/training

./train.sh --n 50              # 50 episodes, 4 concurrent (default)
./train.sh --n 200 --concurrent 8    # larger batch, more parallelism
```

Adjust `--concurrent` to match your GPU/API throughput. Each episode takes ~10–15 min (3 generate → screenshot → evaluate cycles).

Results land in `jobs/<timestamp>/`. Each trial directory contains:
- `logs/verifier/reward.txt` - scalar reward
- `logs/verifier/rollout.jsonl` - training data (3 turns per episode)
- `logs/verifier/scores.json` - per-iteration dimension scores
- `workspace/iterations/` - HTML, PNG, and critique files

---

## Output Format

Each episode writes `logs/verifier/rollout.jsonl` - one record per iteration (3 per episode):

```json
{
  "system": "You are an expert UI designer...",
  "user": "# Minimal Productivity App - Marketing Landing Page\n...",
  "completion": "<!DOCTYPE html>...",
  "reward": 0.7300,
  "metadata": {
    "model": "your-model-name",
    "api_base": "http://localhost:8000/v1",
    "prompt_id": "03",
    "iteration": 3,
    "episode_reward": 0.7300,
    "iteration_score": 0.6850,
    "dimension_scores": {
      "design_quality": 4,
      "originality": 3,
      "craft": 4,
      "brief_adherence": 4
    },
    "failure_modes": ["no_color_personality"],
    "usage": {
      "input_tokens": 1240,
      "output_tokens": 4800
    }
  }
}
```

**Reward assignment:**
- Final iteration (3): full episode reward (final score + trajectory bonus)
- Earlier iterations (1, 2): per-step weighted score

### Aggregating rollouts across a training run

```bash
# Collect all rollout files from a run
find jobs/<timestamp> -name rollout.jsonl -exec cat {} \; > all_rollouts.jsonl

# Sanity check: lines ÷ 3 = number of episodes
wc -l all_rollouts.jsonl

# Reward distribution
python3 -c "
import json, statistics
rewards = [json.loads(l)['reward'] for l in open('all_rollouts.jsonl') if l.strip()]
print(f'n={len(rewards)}  mean={statistics.mean(rewards):.3f}  '
      f'median={statistics.median(rewards):.3f}  '
      f'stdev={statistics.stdev(rewards):.3f}')
"
```

### Feeding into a training framework

```python
import json

rollouts = [json.loads(l) for l in open("all_rollouts.jsonl")]

# For GRPO / reward-weighted SFT
examples = [
    {
        "messages": [
            {"role": "system", "content": r["system"]},
            {"role": "user",   "content": r["user"]},
        ],
        "completion": r["completion"],
        "reward": r["reward"],
    }
    for r in rollouts
]

# Filter to high-reward turns for SFT cold-start
high_quality = [e for e in examples if e["reward"] >= 0.70]
```

---

## Reward Signal

Four dimensions scored 1–5 by Claude Sonnet with calibrated few-shot examples:

| Dimension | Weight | What it measures |
|-----------|--------|-----------------|
| Design quality | 0.35 | Coherent identity, unified mood |
| Originality | 0.30 | Non-generic creative decisions |
| Craft | 0.20 | Typography, spacing, contrast execution |
| Brief adherence | 0.15 | Requirements met, correct tone |

Final reward = weighted average / 5 + trajectory bonus (up to +0.02 for consistent improvement across iterations).

The evaluator is intentionally harsh - scores cluster in [0.4, 0.8]. Above 0.7 is genuinely distinctive design. Below 0.4 is consistent AI defaults (purple gradients, generic blue CTAs, card grids).

### Calibrating the evaluator

The reward signal becomes more consistent once `evaluator/few_shot_examples/` is populated. After your first 5–10 runs:

1. Review HTML/PNG pairs in each trial's `workspace/iterations/`
2. Grade them yourself using `evaluator/rubric.md`
3. Save grades as `evaluator/few_shot_examples/example_N.json`:

```json
{
  "prompt": "Marketing landing page for Focal...",
  "screenshot": "/evaluator/few_shot_examples/example_01.png",
  "critique": {
    "design_quality": { "score": 2, "reason": "..." },
    "originality":    { "score": 1, "reason": "..." },
    "craft":          { "score": 3, "reason": "..." },
    "brief_adherence":{ "score": 4, "reason": "..." },
    "overall_critique": "...",
    "failure_modes": ["purple_gradient_hero", "generic_blue_cta"]
  }
}
```

Aim for 3–5 examples spanning the score range. The evaluator caps at 3 few-shot examples per call.

---

## File Reference

```
training/
├── environment/
│   ├── Dockerfile               Container - Python, Node, Playwright
│   ├── docker-compose.yaml      Mounts evaluator/ and prompts/ from this directory
│   └── scripts/
│       ├── run_episode.sh       Episode entrypoint (Docker CMD)
│       ├── generate.py          Pluggable generator - the model being trained
│       ├── evaluate.py          LLM judge (any OpenAI-compat endpoint)
│       ├── screenshot.js        Playwright screenshot
│       ├── update_scores.py     Accumulates per-iteration scores
│       └── compute_reward.py    Writes reward.txt + rollout.jsonl
├── evaluator/
│   ├── system_prompt.md         Generator system prompt
│   ├── rubric.md                Scoring rubric with failure mode taxonomy
│   └── few_shot_examples/       Populate after first runs for calibration
├── prompts/
│   ├── prompt_01.md             Focal - productivity landing page
│   ├── prompt_02.md             Mika Tanaka - architectural photography portfolio
│   ├── prompt_03.md             FREQ - underground music festival
│   ├── prompt_04.md             Patchwork - developer tool SaaS
│   └── prompt_05.md             Chapter & Verse - independent bookshop
├── tests/
│   └── test.sh                  Harbor verifier - checks reward, rollout, all artifacts
├── task.toml                    Harbor task metadata + env var declarations
├── .env.example                 Copy to .env and fill in model credentials
└── train.sh                     Launch script - ./train.sh --n 50
```

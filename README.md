# CRIT

**Critique-driven Reward for Iterative Training on UI Design**

An AI agent generates HTML/CSS/JS UIs, receives visual critique from an LLM judge, revises, and repeats - 3 iterations per episode. Final reward is a weighted aesthetic score. Rollouts are exported as training data for GRPO or reward-weighted SFT.

---

## How it works

```
prompt → HTML v1 → screenshot → critique → HTML v2 → critique → HTML v3 → reward
```

Each episode runs 3 generate → screenshot → evaluate cycles. The reward signal scores four dimensions:

| Dimension | Weight |
|-----------|--------|
| Design quality | 0.35 |
| Originality | 0.30 |
| Craft | 0.20 |
| Brief adherence | 0.15 |

Scores cluster in [0.4, 0.8]. Above 0.7 is genuinely distinctive design.

---

## Two environments

### `baseline/` - Claude Code as generator

Uses Claude Code CLI as the generator (the agent being evaluated). Good for benchmarking Claude Code's UI generation capability or collecting baseline rollouts.

**Requires:** [Harbor](https://github.com/harbor-framework/harbor), Docker, Claude authenticated via `claude login`

```bash
pip install harbor

cd baseline
./run.sh              # run with prompt 01 (Focal - productivity landing page)
./run.sh --prompt 03  # FREQ - underground music festival
```

Results land in the Harbor jobs directory. See `baseline/` for the full directory structure.

### `training/` - Pluggable generator for RL training

Swaps Claude Code for a configurable generator that accepts any OpenAI-compatible endpoint (vLLM, Together, Fireworks, Anthropic, etc.). Exports `rollout.jsonl` training data per episode.

**Requires:** [Harbor](https://github.com/harbor-framework/harbor), Docker, generator + evaluator API access

```bash
pip install harbor

cd training
cp .env.example .env   # fill in GENERATOR_* and EVALUATOR_API_KEY

# Build the image once (Chromium + Playwright, ~2GB)
docker build -t ui-design-rl environment/

# Run a training batch
./train.sh --n 50              # 50 episodes, 4 concurrent
./train.sh --n 200 --concurrent 8
```

See [training/TRAINING.md](training/TRAINING.md) for the full setup guide, output format, and how to feed rollouts into a training framework.

---

## Prompts

Five UI design briefs, each targeting a different brand voice and failure surface:

| # | Brief |
|---|-------|
| 01 | Focal - minimal productivity app landing page |
| 02 | Mika Tanaka - architectural photographer portfolio |
| 03 | FREQ - underground music festival event page |
| 04 | Patchwork - developer tool SaaS landing page |
| 05 | Chapter & Verse - independent bookshop homepage |

---

## Evaluator

The judge is Claude Sonnet - fixed, not trained. It scores each screenshot strictly against `evaluator/rubric.md` and returns structured JSON with dimension scores and failure mode labels (e.g., `purple_gradient_hero`, `no_color_personality`, `default_card_grid`).

Calibrate it by populating `evaluator/few_shot_examples/` with graded examples after your first few runs. See `evaluator/rubric.md` for the scoring anchors and failure mode taxonomy.

---

## Example output

Prompt 01 — Focal (minimal productivity app). Three iterations, reward **0.98**.

| | v1 | v2 | v3 |
|-|----|----|-----|
| Design quality | 4 | 4 | **5** |
| Originality | 4 | 4 | **5** |
| Craft | 2 | 4 | 4 |
| Brief adherence | 2 | 5 | **5** |

Iteration 1 had strong visual identity but a missing features section. Iteration 2 fixed the content. Iteration 3 resolved remaining craft gaps.

![Focal landing page — iteration 3](examples/focal/v3.png)

See [`examples/focal/`](examples/focal/) for all three iterations and the full scores JSON.

---

## Stack

- **Generator (baseline):** Claude Code CLI (`claude -p`)
- **Generator (training):** Any OpenAI-compatible model endpoint
- **Evaluator:** Claude Sonnet via Anthropic SDK (vision)
- **Screenshots:** Playwright (Chromium, headless)
- **Orchestration:** [Harbor](https://github.com/harbor-framework/harbor)

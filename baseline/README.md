# CRIT - baseline

**Critique-driven Reward for Iterative Training on UI Design**

A Harbor-compatible RL environment where Claude Code generates and refines a UI over 3 iterations based on evaluator critique. Produces a scalar reward signal based on aesthetic quality.

## Episode structure

```
prompt → HTML v1 → critique → HTML v2 → critique → HTML v3 → final score → reward.txt
```

## Stack

- **Generator:** Claude Code CLI (`claude -p`)
- **Evaluator:** Claude Sonnet via Anthropic SDK (vision)
- **Screenshots:** Playwright (Chromium, headless)
- **Orchestration:** [Harbor](https://github.com/harbor-framework/harbor)

## Running

Requires Harbor (`pip install harbor`) and Claude authenticated via `claude login`.

On macOS, credentials are pulled from the keychain automatically. On Linux, set one of:

```bash
# Preferred (includes refresh token)
export CLAUDE_CREDENTIALS_JSON='{"...'

# Fallback (bare access token, ~1h expiry)
export CLAUDE_CODE_OAUTH_TOKEN=sk-ant-oat01-...
```

```bash
# Run with default prompt (01)
./run.sh

# Run a specific prompt (01–05)
./run.sh --prompt 03
```

## Results

Harbor writes job output to `jobs/<timestamp>/` inside whichever directory you run `./run.sh` from (i.e. `baseline/jobs/`). That folder is gitignored.

```
jobs/2026-04-14__16-59-27/
└── baseline-env__<id>/
    ├── artifacts/
    │   ├── v1.html  v1.png       # iteration 1
    │   ├── v2.html  v2.png       # iteration 2
    │   └── v3.html  v3.png       # iteration 3 (final)
    └── verifier/
        ├── reward.txt            # scalar reward in [0, 1]
        └── scores.json           # per-iteration dimension scores
```

Quick read after a run:

```bash
# Reward
cat jobs/*/*/verifier/reward.txt

# Full scores
cat jobs/*/*/verifier/scores.json | python3 -m json.tool
```

To write jobs elsewhere, pass `--jobs-dir <path>` to `run.sh`.

## Prompts

| # | Brief |
|---|-------|
| 01 | Focal - minimal productivity app landing page |
| 02 | Mika Tanaka - architectural photographer portfolio |
| 03 | FREQ - underground music festival event page |
| 04 | Patchwork - developer tool SaaS landing page |
| 05 | Chapter & Verse - independent bookshop homepage |

## Directory structure

```
baseline/
├── run.sh                       # Entry point - runs Harbor
├── task.toml                    # Harbor task config
├── instruction.md               # Agent instruction (run the episode)
├── prompts/                     # Five UI design briefs
├── environment/
│   ├── Dockerfile
│   ├── docker-compose.yaml
│   └── scripts/
│       ├── run_episode.sh       # Main orchestration
│       ├── screenshot.js        # Playwright screenshot
│       ├── evaluate.py          # LLM judge
│       ├── update_scores.py     # Append iteration scores
│       └── compute_reward.py    # Final reward calculation
├── evaluator/
│   ├── system_prompt.md         # Generator system prompt
│   ├── rubric.md                # Evaluation rubric
│   └── few_shot_examples/       # Populate after first runs
└── tests/
    └── test.sh
```

## Few-shot calibration

After running 3–5 episodes, grade outputs yourself using `evaluator/rubric.md` and save to `evaluator/few_shot_examples/example_N.json`. Schema:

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

import json
import argparse
from pathlib import Path

WEIGHTS = {
    "design_quality": 0.35,
    "originality": 0.30,
    "craft": 0.20,
    "brief_adherence": 0.15,
}


def compute(scores_path: str, output_path: str,
            rollout_raw: str | None = None, rollout_out: str | None = None):
    data = json.loads(open(scores_path).read())
    iterations = data["iterations"]

    if not iterations:
        with open(output_path, "w") as f:
            f.write("0.0000")
        return

    # Primary reward: final iteration score
    final = iterations[-1]
    final_score = sum(
        final[dim]["score"] * weight
        for dim, weight in WEIGHTS.items()
    ) / 5.0

    # Bonus: improvement trajectory
    trajectory_bonus = 0.0
    if len(iterations) >= 2:
        for i in range(1, len(iterations)):
            prev_avg = sum(iterations[i - 1][d]["score"] for d in WEIGHTS) / 4
            curr_avg = sum(iterations[i][d]["score"] for d in WEIGHTS) / 4
            if curr_avg > prev_avg:
                trajectory_bonus += 0.01
    reward = min(final_score + trajectory_bonus, 1.0)

    with open(output_path, "w") as f:
        f.write(f"{reward:.4f}")

    print(f"\n=== Reward Summary ===")
    print(f"Final iteration scores:")
    for dim, weight in WEIGHTS.items():
        score = final[dim]["score"]
        print(f"  {dim}: {score}/5 (weight {weight})")
    print(f"Final score:       {final_score:.4f}")
    print(f"Trajectory bonus:  {trajectory_bonus:.4f}")
    print(f"Total reward:      {reward:.4f}")

    all_failures = []
    for it in iterations:
        all_failures.extend(it.get("failure_modes", []))
    if all_failures:
        print(f"\nFailure modes observed: {list(set(all_failures))}")

    # ── Export rollout.jsonl ───────────────────────────────────────────────
    # Each iteration becomes one training example:
    #   { system, user, completion, reward, metadata }
    # The episode reward is attached to the final iteration.
    # Earlier iterations get their per-step score so the training loop
    # can weight or filter by quality.
    if rollout_raw and rollout_out and Path(rollout_raw).exists():
        raw_entries = [
            json.loads(line)
            for line in Path(rollout_raw).read_text().splitlines()
            if line.strip()
        ]

        prompt_id = data.get("prompt", "").split("prompt_")[-1].replace(".md", "")
        out_entries = []

        for i, (entry, iter_data) in enumerate(zip(raw_entries, iterations)):
            iter_num = i + 1
            iter_score = sum(
                iter_data[dim]["score"] * w / 5.0
                for dim, w in WEIGHTS.items()
            )
            out_entries.append({
                # Training signal
                "system": entry["system"],
                "user": entry["user"],
                "completion": entry["completion"],
                # Reward: final iteration gets the full episode reward,
                # earlier iterations get their per-step score.
                "reward": round(reward if iter_num == len(iterations) else iter_score, 4),
                # Metadata for filtering / analysis
                "metadata": {
                    "model": entry["model"],
                    "api_base": entry["api_base"],
                    "prompt_id": prompt_id,
                    "iteration": iter_num,
                    "episode_reward": round(reward, 4),
                    "iteration_score": round(iter_score, 4),
                    "dimension_scores": {
                        dim: iter_data[dim]["score"] for dim in WEIGHTS
                    },
                    "failure_modes": iter_data.get("failure_modes", []),
                    "usage": entry.get("usage", {}),
                },
            })

        with open(rollout_out, "w") as f:
            for e in out_entries:
                f.write(json.dumps(e) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--scores", required=True)
    parser.add_argument("--output", required=True, help="Write reward scalar here")
    parser.add_argument("--rollout-raw", help="Raw per-iteration JSONL from generate.py")
    parser.add_argument("--rollout-out", help="Write final rollout.jsonl here")
    args = parser.parse_args()
    compute(args.scores, args.output, args.rollout_raw, args.rollout_out)

import json
import argparse

WEIGHTS = {
    "design_quality": 0.35,
    "originality": 0.30,
    "craft": 0.20,
    "brief_adherence": 0.15
}

def compute(scores_path: str, output_path: str):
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
    # Small reward for consistent improvement across iterations
    if len(iterations) >= 2:
        trajectory_bonus = 0.0
        for i in range(1, len(iterations)):
            prev = iterations[i-1]
            curr = iterations[i]
            prev_avg = sum(prev[d]["score"] for d in WEIGHTS) / 4
            curr_avg = sum(curr[d]["score"] for d in WEIGHTS) / 4
            if curr_avg > prev_avg:
                trajectory_bonus += 0.01  # Small bonus per improving iteration
        reward = min(final_score + trajectory_bonus, 1.0)
    else:
        reward = final_score

    # Write reward
    with open(output_path, "w") as f:
        f.write(f"{reward:.4f}")

    # Print summary
    print(f"\n=== Reward Summary ===")
    print(f"Final iteration scores:")
    for dim, weight in WEIGHTS.items():
        score = final[dim]["score"]
        print(f"  {dim}: {score}/5 (weight {weight})")
    print(f"Final score: {final_score:.4f}")
    print(f"Trajectory bonus: {reward - final_score:.4f}")
    print(f"Total reward: {reward:.4f}")

    # Print failure modes across all iterations
    all_failures = []
    for it in iterations:
        all_failures.extend(it.get("failure_modes", []))
    if all_failures:
        print(f"\nFailure modes observed: {list(set(all_failures))}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--scores", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    compute(args.scores, args.output)

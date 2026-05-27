import json
import argparse
from pathlib import Path

def update(scores_path: str, critique_file: str, iteration: int):
    data = json.loads(open(scores_path).read())

    try:
        critique = json.loads(Path(critique_file).read_text())
    except json.JSONDecodeError:
        # Fallback if evaluator returns malformed JSON
        critique = {
            "design_quality": {"score": 1, "reason": "parse error"},
            "originality": {"score": 1, "reason": "parse error"},
            "craft": {"score": 1, "reason": "parse error"},
            "brief_adherence": {"score": 1, "reason": "parse error"},
            "overall_critique": "evaluation failed",
            "failure_modes": ["evaluation_parse_error"]
        }

    critique["iteration"] = iteration
    data["iterations"].append(critique)

    with open(scores_path, "w") as f:
        json.dump(data, f, indent=2)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--scores", required=True)
    parser.add_argument("--critique-file", required=True)
    parser.add_argument("--iter", type=int, required=True)
    args = parser.parse_args()
    update(args.scores, args.critique_file, args.iter)

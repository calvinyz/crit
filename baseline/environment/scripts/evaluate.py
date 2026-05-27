import base64
import json
import argparse
import os
import subprocess
from pathlib import Path

WEIGHTS = {
    "design_quality": 0.35,
    "originality": 0.30,
    "craft": 0.20,
    "brief_adherence": 0.15
}

def encode_image(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()

def load_few_shots(few_shots_dir: str) -> list:
    examples = []
    p = Path(few_shots_dir)
    for f in sorted(p.glob("*.json")):
        try:
            examples.append(json.loads(f.read_text()))
        except Exception as e:
            print(f"Warning: could not load {f}: {e}")
    return examples

def evaluate(html: str, screenshot_path: str, rubric_path: str,
             few_shots_dir: str, iteration: int, prompt_text: str) -> dict:
    rubric = Path(rubric_path).read_text()
    few_shots = load_few_shots(few_shots_dir)

    system = f"""You are a harsh, expert UI design critic with 15 years of
professional experience. You have extremely high standards and do not
flatter mediocre work.

{rubric}

CRITICAL: You must output valid JSON only. No explanation before or after.
No markdown fences. Raw JSON matching this exact schema:

{{
  "design_quality": {{
    "score": <integer 1-5>,
    "reason": "<specific critique referencing concrete elements>"
  }},
  "originality": {{
    "score": <integer 1-5>,
    "reason": "<specific critique>"
  }},
  "craft": {{
    "score": <integer 1-5>,
    "reason": "<specific critique>"
  }},
  "brief_adherence": {{
    "score": <integer 1-5>,
    "reason": "<specific critique>"
  }},
  "overall_critique": "<what the generator must change next iteration>",
  "failure_modes": ["<specific label>", "<specific label>"]
}}

Failure mode labels must be specific: e.g. "generic_blue_cta",
"no_visual_hierarchy", "inconsistent_spacing", "default_card_grid",
"purple_gradient_hero", "system_font_only", "no_color_personality"."""

    turns = []

    # Few-shot examples as conversation turns (capped at 3)
    for ex in few_shots[:3]:
        user_content = []
        if ex.get("screenshot") and Path(ex["screenshot"]).exists():
            user_content.append({
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": encode_image(ex["screenshot"])
                }
            })
        user_content.append({
            "type": "text",
            "text": f"Client brief: {ex.get('prompt', 'N/A')}\n\nGrade this UI submission."
        })
        turns.append({"type": "user", "message": {"role": "user", "content": user_content}})
        turns.append({
            "type": "assistant",
            "message": {"role": "assistant", "content": [
                {"type": "text", "text": json.dumps(ex["critique"], indent=2)}
            ]}
        })

    # Final evaluation request
    turns.append({
        "type": "user",
        "message": {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": encode_image(screenshot_path)
                    }
                },
                {
                    "type": "text",
                    "text": (
                        f"Client brief: {prompt_text}\n\n"
                        f"This is iteration {iteration}/3 of the generation process.\n"
                        "Grade this UI submission strictly against the rubric.\n"
                        "Be harsh. Mediocre work should score 2-3, not 4-5.\n"
                        "Identify specific failure modes with precise language."
                    )
                }
            ]
        }
    })

    proc = subprocess.run(
        [
            "claude",
            "--print", "--verbose",
            "--input-format=stream-json",
            "--output-format=stream-json",
            "--model", "claude-sonnet-4-6",
            "--system-prompt", system,
        ],
        input="\n".join(json.dumps(t) for t in turns),
        capture_output=True,
        text=True,
        env=os.environ.copy(),
        timeout=120,
    )

    for line in proc.stdout.splitlines():
        try:
            d = json.loads(line)
            if d.get("type") == "result":
                raw = d["result"].strip()
                if raw.startswith("```"):
                    raw = "\n".join(raw.split("\n")[1:-1])
                return json.loads(raw)
        except Exception:
            continue

    raise RuntimeError(
        f"Evaluator produced no result.\n"
        f"STDOUT: {proc.stdout[:500]}\n"
        f"STDERR: {proc.stderr[:300]}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--html", required=True)
    parser.add_argument("--screenshot", required=True)
    parser.add_argument("--rubric", required=True)
    parser.add_argument("--few-shots", required=True)
    parser.add_argument("--iter", type=int, required=True)
    parser.add_argument("--prompt-file", required=True)
    args = parser.parse_args()

    html = Path(args.html).read_text()
    prompt_text = Path(args.prompt_file).read_text()
    result = evaluate(
        html, args.screenshot, args.rubric,
        args.few_shots, args.iter, prompt_text
    )
    print(json.dumps(result, indent=2))

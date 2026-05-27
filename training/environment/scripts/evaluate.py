"""
Configurable LLM judge for the UI design RL environment.

Uses any OpenAI-compatible endpoint. Defaults to Claude Sonnet via Anthropic SDK
if no EVALUATOR_API_BASE is set.

Env vars:
  EVALUATOR_MODEL      Model identifier        (default: claude-sonnet-4-6)
  EVALUATOR_API_BASE   OpenAI-compat base URL  (default: Anthropic native)
  EVALUATOR_API_KEY    API key                 (default: ANTHROPIC_API_KEY)
"""

import base64
import json
import os
import argparse
from pathlib import Path

EVALUATOR_MODEL = os.environ.get("EVALUATOR_MODEL", "claude-sonnet-4-6")
EVALUATOR_API_BASE = os.environ.get("EVALUATOR_API_BASE", "")
EVALUATOR_API_KEY = (
    os.environ.get("EVALUATOR_API_KEY")
    or os.environ.get("ANTHROPIC_API_KEY", "")
)

WEIGHTS = {
    "design_quality": 0.35,
    "originality": 0.30,
    "craft": 0.20,
    "brief_adherence": 0.15,
}


def encode_image(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def load_few_shots(few_shots_dir: str) -> list:
    examples = []
    for f in sorted(Path(few_shots_dir).glob("*.json")):
        try:
            examples.append(json.loads(f.read_text()))
        except Exception as e:
            print(f"Warning: could not load {f}: {e}")
    return examples


def to_openai_image(b64: str) -> dict:
    return {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}


def to_anthropic_image(b64: str) -> dict:
    return {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": b64}}


def call_model(system: str, messages_openai: list) -> str:
    """messages_openai uses OpenAI content format (image_url). Converted for Anthropic if needed."""
    if EVALUATOR_API_BASE:
        from openai import OpenAI
        client = OpenAI(base_url=EVALUATOR_API_BASE, api_key=EVALUATOR_API_KEY or "none")
        resp = client.chat.completions.create(
            model=EVALUATOR_MODEL,
            messages=[{"role": "system", "content": system}] + messages_openai,
            max_tokens=1000,
            temperature=0.0,
        )
        return resp.choices[0].message.content.strip()
    else:
        # Convert image_url blocks → Anthropic source blocks
        import anthropic

        def convert(content):
            if isinstance(content, str):
                return [{"type": "text", "text": content}]
            out = []
            for block in content:
                if block.get("type") == "image_url":
                    url = block["image_url"]["url"]
                    b64 = url.split(",", 1)[1]
                    out.append(to_anthropic_image(b64))
                else:
                    out.append(block)
            return out

        messages_anthropic = [
            {"role": m["role"], "content": convert(m["content"])}
            for m in messages_openai
        ]
        client = anthropic.Anthropic(api_key=EVALUATOR_API_KEY)
        resp = client.messages.create(
            model=EVALUATOR_MODEL,
            system=system,
            messages=messages_anthropic,
            max_tokens=1000,
        )
        return resp.content[0].text.strip()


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

    messages = []

    # Few-shot examples as conversation turns (capped at 3)
    for ex in few_shots[:3]:
        user_content = []
        if ex.get("screenshot") and Path(ex["screenshot"]).exists():
            user_content.append(to_openai_image(encode_image(ex["screenshot"])))
        user_content.append({
            "type": "text",
            "text": f"Client brief: {ex.get('prompt', 'N/A')}\n\nGrade this UI submission.",
        })
        messages.append({"role": "user", "content": user_content})
        messages.append({
            "role": "assistant",
            "content": json.dumps(ex["critique"], indent=2),
        })

    # Current evaluation request
    messages.append({
        "role": "user",
        "content": [
            to_openai_image(encode_image(screenshot_path)),
            {
                "type": "text",
                "text": (
                    f"Client brief: {prompt_text}\n\n"
                    f"This is iteration {iteration}/3 of the generation process.\n"
                    "Grade this UI submission strictly against the rubric.\n"
                    "Be harsh. Mediocre work should score 2-3, not 4-5.\n"
                    "Identify specific failure modes with precise language."
                ),
            },
        ],
    })

    raw = call_model(system, messages)
    if raw.startswith("```"):
        raw = "\n".join(raw.split("\n")[1:-1])
    return json.loads(raw)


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
        args.few_shots, args.iter, prompt_text,
    )
    print(json.dumps(result, indent=2))

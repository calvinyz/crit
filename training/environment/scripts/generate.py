#!/usr/bin/env python3
"""
Pluggable HTML generator for the UI design RL environment.

This is the model being trained. Swap in any checkpoint via env vars.

Default (no GENERATOR_API_BASE): Anthropic API via ANTHROPIC_API_KEY.
Training mode: set GENERATOR_API_BASE to a vLLM or any OpenAI-compat endpoint.

Env vars:
  GENERATOR_MODEL      Model identifier        (default: claude-sonnet-4-6)
  GENERATOR_API_BASE   OpenAI-compat base URL  (default: Anthropic native)
  GENERATOR_API_KEY    API key for the above   (default: ANTHROPIC_API_KEY)
"""

import os
import sys
import json
import argparse
from pathlib import Path

MODEL = os.environ.get("GENERATOR_MODEL", "claude-sonnet-4-6")
API_BASE = os.environ.get("GENERATOR_API_BASE", "")
API_KEY = os.environ.get("GENERATOR_API_KEY") or os.environ.get("ANTHROPIC_API_KEY", "")


def generate(system: str, user_msg: str) -> tuple[str, dict]:
    if API_BASE:
        # OpenAI-compatible endpoint: vLLM, Together, Fireworks, custom, etc.
        from openai import OpenAI
        client = OpenAI(base_url=API_BASE, api_key=API_KEY or "none")
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_msg},
            ],
            max_tokens=8000,
            temperature=1.0,
        )
        text = resp.choices[0].message.content
        usage = {
            "input_tokens": resp.usage.prompt_tokens,
            "output_tokens": resp.usage.completion_tokens,
        }
    else:
        # Anthropic native SDK (default for dev/eval)
        import anthropic
        client = anthropic.Anthropic(api_key=API_KEY)
        resp = client.messages.create(
            model=MODEL,
            system=system,
            messages=[{"role": "user", "content": user_msg}],
            max_tokens=8000,
        )
        text = resp.content[0].text
        usage = {
            "input_tokens": resp.usage.input_tokens,
            "output_tokens": resp.usage.output_tokens,
        }

    # Strip markdown fences if model wraps output anyway
    lines = text.split("\n")
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].startswith("```"):
        lines = lines[:-1]

    return "\n".join(lines), usage


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--system", required=True, help="System prompt (text or file path)")
    parser.add_argument("--user", required=True, help="User message (text or file path)")
    parser.add_argument("--output", required=True, help="Write HTML to this file")
    parser.add_argument("--rollout", help="Append raw rollout entry to this JSONL")
    args = parser.parse_args()

    system_path = Path(args.system)
    system = system_path.read_text() if system_path.exists() else args.system

    user_path = Path(args.user)
    user_msg = user_path.read_text() if user_path.exists() else args.user

    html, usage = generate(system, user_msg)
    Path(args.output).write_text(html)

    if args.rollout:
        entry = {
            "model": MODEL,
            "api_base": API_BASE or "anthropic",
            "system": system,
            "user": user_msg,
            "completion": html,
            "usage": usage,
        }
        with open(args.rollout, "a") as f:
            f.write(json.dumps(entry) + "\n")

    print(html, end="", flush=True)

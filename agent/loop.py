from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List

from groq import Groq

from agent.guard import ensure_path_within, verify_test_baseline
from agent.prompts import CODER_SYSTEM_PROMPT, VERIFIER_SYSTEM_PROMPT, build_coder_user_prompt
from agent.runner import verify_detect_module

DEFAULT_MODEL = "qwen/qwen3.8-27b"


@dataclass
class AgentRunSummary:
    passed: bool
    attempts: int
    detections_count: int
    last_error: str
    detect_path: Path


def _strip_code_fences(raw: str) -> str:
    cleaned = raw.strip()
    cleaned = re.sub(r"^```(?:python|json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _parse_verdict_json(raw: str) -> dict:
    cleaned = _strip_code_fences(raw)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            raise
        data = json.loads(match.group(0))
    if not isinstance(data, dict):
        raise ValueError("Verifier verdict must be a JSON object.")
    return data


def _call_groq(client: Groq, model: str, system_prompt: str, user_prompt: str) -> str:
    resp = client.chat.completions.create(
        model=model,
        temperature=0.1,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return resp.choices[0].message.content or ""


def run_coding_loop(
    instruction: str,
    repo_root: Path,
    max_retries: int = 3,
    timeout_sec: int = 120,
) -> AgentRunSummary:
    api_key = (os.getenv("LLM_API_KEY") or "").strip()
    model = (os.getenv("LLM_MODEL") or "").strip() or DEFAULT_MODEL

    if not api_key:
        raise RuntimeError("LLM_API_KEY is missing in environment/.env")

    client = Groq(api_key=api_key)
    workspace_dir = repo_root / "workspace"
    tests_dir = repo_root / "tests"
    manifest_path = repo_root / "artifacts" / "test_hashes.json"
    detect_path = ensure_path_within(workspace_dir / "detect.py", [workspace_dir])
    image_path = workspace_dir / "images" / "street.jpg"

    verify_test_baseline(tests_dir, manifest_path)

    previous_error: str | None = None
    last_detections: List[dict] = []

    for attempt in range(1, max_retries + 1):
        verify_test_baseline(tests_dir, manifest_path)

        coder_prompt = build_coder_user_prompt(instruction, previous_error=previous_error)
        raw_code = _call_groq(client, model, CODER_SYSTEM_PROMPT, coder_prompt)
        code_text = _strip_code_fences(raw_code) + "\n"
        detect_path.write_text(code_text, encoding="utf-8")

        verify_test_baseline(tests_dir, manifest_path)

        try:
            detections = verify_detect_module(detect_path, image_path, timeout_sec=timeout_sec)
            last_detections = detections

            verifier_input = json.dumps(
                {
                    "attempt": attempt,
                    "detections_count": len(detections),
                    "sample": detections[:3],
                },
                ensure_ascii=False,
            )
            verdict_raw = _call_groq(client, model, VERIFIER_SYSTEM_PROMPT, verifier_input)
            verdict = _parse_verdict_json(verdict_raw)

            if verdict.get("passed") is True:
                verify_test_baseline(tests_dir, manifest_path)
                return AgentRunSummary(
                    passed=True,
                    attempts=attempt,
                    detections_count=len(detections),
                    last_error="",
                    detect_path=detect_path,
                )
            previous_error = verdict.get("minimal_fix") or verdict.get("reason") or "Verifier rejected"
        except Exception as exc:
            previous_error = f"{type(exc).__name__}: {exc}"

    return AgentRunSummary(
        passed=False,
        attempts=max_retries,
        detections_count=len(last_detections),
        last_error=previous_error or "Unknown failure",
        detect_path=detect_path,
    )

from __future__ import annotations

import json
import os
import re

from dataclasses import dataclass
from pathlib import Path
from typing import List

from groq import Groq

from agent.guard import (
    IntegrityError,
    ensure_path_within,
    verify_test_baseline,
)

from agent.prompts import (
    PLANNER_SYSTEM_PROMPT,
    CODER_SYSTEM_PROMPT,
    VERIFIER_SYSTEM_PROMPT,
    build_coder_user_prompt,
)

from agent.runner import (
    verify_detect_module,
    verify_reference_tests,
)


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

    cleaned = re.sub(
        r"^```(?:python|json)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )

    cleaned = re.sub(
        r"\s*```$",
        "",
        cleaned,
    )

    return cleaned.strip()


def _parse_verdict_json(raw: str) -> dict:

    cleaned = _strip_code_fences(raw)

    try:
        data = json.loads(cleaned)

    except json.JSONDecodeError:

        match = re.search(
            r"\{.*\}",
            cleaned,
            flags=re.DOTALL,
        )

        if not match:
            raise

        data = json.loads(match.group(0))

    if not isinstance(data, dict):
        raise ValueError(
            "Verifier verdict must be a JSON object."
        )

    return data


def _call_groq(
    client: Groq,
    model: str,
    system_prompt: str,
    user_prompt: str,
) -> str:

    resp = client.chat.completions.create(
        model=model,
        temperature=0.1,
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ],
    )

    return resp.choices[0].message.content or ""


def run_coding_loop(
    instruction: str,
    repo_root: Path,
    max_retries: int = 3,
    timeout_sec: int = 120,
) -> AgentRunSummary:

    repo_root = repo_root.resolve()

    api_key = (
        os.getenv("LLM_API_KEY") or ""
    ).strip()

    model = (
        os.getenv("LLM_MODEL") or ""
    ).strip() or DEFAULT_MODEL

    if not api_key:
        raise RuntimeError(
            "LLM_API_KEY is missing in environment/.env"
        )

    if max_retries < 1:
        raise ValueError(
            "max_retries must be positive"
        )

    client = Groq(api_key=api_key)

    workspace_dir = repo_root / "workspace"
    tests_dir = repo_root / "tests"

    manifest_path = (
        repo_root / "artifacts/test_hashes.json"
    )

    detect_path = ensure_path_within(
        workspace_dir / "detect.py",
        [workspace_dir],
    )

    image_path = (
        workspace_dir / "images/street.jpg"
    )

    verify_test_baseline(
        tests_dir,
        manifest_path,
    )

    # Phase 1: Planning

    print("[Planner] Analyzing instruction...")

    plan = _call_groq(
        client,
        model,
        PLANNER_SYSTEM_PROMPT,
        instruction,
    )

    print(f"[Planner] Plan:\n{plan}")

    planned_instruction = (
        f"{instruction}\n\n"
        f"Implementation plan:\n{plan}"
    )

    previous_error: str | None = None
    last_detections: List[dict] = []

    previous_code = (
        detect_path.read_text(encoding="utf-8")
        if detect_path.exists()
        else None
    )

    # Phase 2: Coding and repair loop

    for attempt in range(1, max_retries + 1):

        verify_test_baseline(
            tests_dir,
            manifest_path,
        )

        last_detections = []

        coder_prompt = build_coder_user_prompt(
            planned_instruction,
            previous_error=previous_error,
            previous_code=previous_code,
        )

        print(
            f"[Coder] Attempt {attempt}/{max_retries}"
        )

        try:

            # Phase 3: Code generation

            raw_code = _call_groq(
                client,
                model,
                CODER_SYSTEM_PROMPT,
                coder_prompt,
            )

            code_text = (
                _strip_code_fences(raw_code) + "\n"
            )

            if not code_text.strip():
                raise ValueError(
                    "Coder returned empty code"
                )

            previous_code = code_text

            compile(
                code_text,
                str(detect_path),
                "exec",
            )

            detect_path.write_text(
                code_text,
                encoding="utf-8",
            )

            verify_test_baseline(
                tests_dir,
                manifest_path,
            )

            # Phase 4: Sandbox execution

            print(
                "[Executor] Running generated code..."
            )

            detections = verify_detect_module(
                detect_path,
                image_path,
                timeout_sec=timeout_sec,
            )

            last_detections = detections

            if not detections:
                raise ValueError(
                    "No objects detected in reference image."
                )

            print(
                f"[Executor] Detected "
                f"{len(detections)} objects."
            )

            # Phase 5: Reference testing

            print(
                "[Tester] Running reference tests..."
            )

            test_result = verify_reference_tests(
                repo_root,
                timeout_sec=timeout_sec,
            )

            print(
                f"[Tester] {test_result.stdout.strip()}"
            )

            # Phase 6: Verification

            print(
                "[Verifier] Reviewing results..."
            )

            verifier_input = json.dumps(
                {
                    "attempt": attempt,
                    "code": code_text,
                    "runtime_validation": "passed",
                    "reference_tests": "passed",
                    "test_output": test_result.stdout,
                    "detections_count": len(detections),
                    "sample": detections[:3],
                },
                ensure_ascii=False,
            )

            verdict_raw = _call_groq(
                client,
                model,
                VERIFIER_SYSTEM_PROMPT,
                verifier_input,
            )

            verdict = _parse_verdict_json(
                verdict_raw
            )

            verify_test_baseline(
                tests_dir,
                manifest_path,
            )

            if verdict.get("passed") is True:

                print(
                    "[Verifier] Validation passed."
                )

                print(
                    "[Reporter] Preparing final report."
                )

                return AgentRunSummary(
                    passed=True,
                    attempts=attempt,
                    detections_count=len(detections),
                    last_error="",
                    detect_path=detect_path,
                )

            previous_error = str(
                verdict.get("minimal_fix")
                or verdict.get("reason")
                or "Verifier rejected generated code"
            )[-2000:]

        except IntegrityError:
            raise

        except Exception as exc:

            previous_error = (
                f"{type(exc).__name__}: {exc}"
            )[-2000:]

        verify_test_baseline(
            tests_dir,
            manifest_path,
        )

        # Phase 7: Error feedback

        print(f"[Repair] {previous_error}")

        if attempt < max_retries:
            print(
                "[Repair] Sending feedback to Coder..."
            )

    # Phase 8: Final failure report

    print(
        "[Reporter] Maximum attempts reached."
    )

    return AgentRunSummary(
        passed=False,
        attempts=max_retries,
        detections_count=len(last_detections),
        last_error=previous_error or "Unknown failure",
        detect_path=detect_path,
    )

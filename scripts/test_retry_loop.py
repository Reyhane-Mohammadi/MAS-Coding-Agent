
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from dotenv import load_dotenv

import agent.loop as loop


ROOT = Path(__file__).resolve().parents[1]
DETECT_PATH = ROOT / "workspace/detect.py"

REPORT_PATH = (
    ROOT / "results/retry_experiment.json"
)


def main():

    load_dotenv(ROOT / ".env")

    original_code = DETECT_PATH.read_bytes()
    original_call = loop._call_groq

    coder_calls = 0
    feedback_received = False

    def controlled_call(
        client,
        model,
        system_prompt,
        user_prompt,
    ):

        nonlocal coder_calls
        nonlocal feedback_received

        if system_prompt == loop.CODER_SYSTEM_PROMPT:

            coder_calls += 1

            if coder_calls == 1:

                print(
                    "[Experiment] Injecting failure "
                    "into first Coder response."
                )

                return '''
def detect(image_path: str) -> list[dict]:
    raise RuntimeError("Controlled retry failure")
'''

            if "Controlled retry failure" in user_prompt:

                feedback_received = True

                print(
                    "[Experiment] Error feedback "
                    "successfully received by Coder."
                )

        return original_call(
            client,
            model,
            system_prompt,
            user_prompt,
        )

    try:

        instruction = (
            "Create detect.py with a detect(image_path) "
            "function using YOLOv8s. Return a list of "
            "dictionaries with label, confidence and box."
        )

        with patch.object(
            loop,
            "_call_groq",
            side_effect=controlled_call,
        ):

            summary = loop.run_coding_loop(
                instruction=instruction,
                repo_root=ROOT,
                max_retries=3,
                timeout_sec=180,
            )

        experiment_passed = (
            summary.passed
            and summary.attempts >= 2
            and feedback_received
            and summary.detections_count > 0
        )

        report = {
            "experiment": "Controlled retry loop",
            "fault_injected": coder_calls >= 1,
            "feedback_received": feedback_received,
            "success": experiment_passed,
            "agent_passed": summary.passed,
            "attempts": summary.attempts,
            "coder_calls": coder_calls,
            "detections": summary.detections_count,
            "last_error": summary.last_error,
        }

        REPORT_PATH.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        REPORT_PATH.write_text(
            json.dumps(report, indent=2),
            encoding="utf-8",
        )

        print("\n===== RETRY EXPERIMENT RESULTS =====")

        for key, value in report.items():
            print(f"{key}: {value}")

        print(f"\nReport saved: {REPORT_PATH}")

        return 0 if experiment_passed else 1

    finally:

        DETECT_PATH.write_bytes(original_code)

        print("[Experiment] Original code restored.")


if __name__ == "__main__":
    raise SystemExit(main())

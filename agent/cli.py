from __future__ import annotations

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv

from agent.loop import run_coding_loop
from agent.reporter import build_run_report, save_run_report

DEFAULT_INSTRUCTION = (
    "Create detect.py with a detect(image_path) function using YOLO to detect objects "
    "in images/street.jpg. Return a list of dicts, each with keys: "
    "'label' (str), 'confidence' (float in [0, 1]), and 'box' ([x1, y1, x2, y2] in pixels)."
)


def main() -> int:
    parser = argparse.ArgumentParser(description="MAS Coding Agent CLI")
    parser.add_argument("--instruction", default=DEFAULT_INSTRUCTION, help="Natural language task")
    parser.add_argument("--max-retries", type=int, default=None, help="Max loop attempts")
    parser.add_argument("--timeout", type=int, default=None, help="Sandbox timeout in seconds")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    load_dotenv(repo_root / ".env")

    max_retries = args.max_retries or int(os.getenv("MAX_RETRIES", "3"))
    timeout_sec = args.timeout or int(os.getenv("SANDBOX_TIMEOUT_SEC", "120"))

    summary = run_coding_loop(
        instruction=args.instruction,
        repo_root=repo_root,
        max_retries=max_retries,
        timeout_sec=timeout_sec,
    )

    report_path = repo_root / "artifacts" / "last_run_report.md"
    save_run_report(report_path, args.instruction, summary)
    print(build_run_report(args.instruction, summary))
    print(f"Report saved to: {report_path}")
    return 0 if summary.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
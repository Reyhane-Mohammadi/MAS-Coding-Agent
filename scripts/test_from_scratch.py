
import json
import time
from pathlib import Path

from dotenv import load_dotenv
from agent.loop import run_coding_loop


ROOT = Path(__file__).resolve().parents[1]
DETECT_PATH = ROOT / "workspace/detect.py"
REPORT_PATH = ROOT / "results/from_scratch_experiment.json"


def main():

    load_dotenv(ROOT / ".env")

    original_code = DETECT_PATH.read_bytes()

    try:

        DETECT_PATH.unlink()

        assert not DETECT_PATH.exists()

        print("[Experiment] Existing detect.py removed.")
        print("[Experiment] Starting generation from scratch.")

        started = time.perf_counter()

        summary = run_coding_loop(
            instruction=(
                "Create detect.py from scratch with a "
                "detect(image_path) function using YOLOv8s. "
                "Return a list of dictionaries containing "
                "label, confidence and box."
            ),
            repo_root=ROOT,
            max_retries=3,
            timeout_sec=180,
        )

        duration = time.perf_counter() - started

        report = {
            "experiment": "Generation from scratch",
            "initial_file_exists": False,
            "generated_file_exists": DETECT_PATH.exists(),
            "success": (
                summary.passed
                and DETECT_PATH.exists()
                and summary.detections_count > 0
            ),
            "attempts": summary.attempts,
            "detections": summary.detections_count,
            "duration_sec": round(duration, 2),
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

        print("\n===== FROM SCRATCH RESULTS =====")

        for key, value in report.items():
            print(f"{key}: {value}")

        print(f"\nReport saved: {REPORT_PATH}")

        return 0 if report["success"] else 1

    finally:

        DETECT_PATH.write_bytes(original_code)

        print("[Experiment] Original code restored.")


if __name__ == "__main__":
    raise SystemExit(main())

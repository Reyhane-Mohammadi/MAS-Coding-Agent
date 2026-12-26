
from pathlib import Path
from dotenv import load_dotenv

from agent.loop import run_coding_loop
from agent.runner import verify_detect_module


ROOT = Path(__file__).resolve().parents[1]
DETECT_PATH = ROOT / "workspace/detect.py"
IMAGE_PATH = ROOT / "workspace/images/street.jpg"


def main():
    load_dotenv(ROOT / ".env")

    original_code = DETECT_PATH.read_bytes()

    try:
        print("[Experiment] Injecting controlled error...")

        broken_code = """
def detect(image_path: str) -> list[dict]:
    raise RuntimeError("Simulated detection failure")
"""

        DETECT_PATH.write_text(
            broken_code,
            encoding="utf-8",
        )

        try:
            verify_detect_module(
                DETECT_PATH,
                IMAGE_PATH,
                timeout_sec=180,
            )
        except RuntimeError as exc:
            if "Simulated detection failure" not in str(exc):
                raise
            print("[Experiment] Initial failure confirmed.")
        else:
            raise AssertionError("Expected failure was not detected")

        instruction = (
            "Repair the broken detect.py implementation. "
            "Identify and fix the existing runtime error. "
            "Implement object detection using YOLOv8s. "
            "Preserve the required detection contract."
        )

        summary = run_coding_loop(
            instruction=instruction,
            repo_root=ROOT,
            max_retries=3,
            timeout_sec=180,
        )

        print("\n===== SELF-REPAIR RESULTS =====")
        print(f"Success: {summary.passed}")
        print(f"Attempts: {summary.attempts}")
        print(f"Detections: {summary.detections_count}")
        print(f"Last error: {summary.last_error or 'None'}")

        return 0 if summary.passed else 1

    finally:
        DETECT_PATH.write_bytes(original_code)
        print("[Experiment] Original code restored.")


if __name__ == "__main__":
    raise SystemExit(main())

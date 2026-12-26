
from __future__ import annotations


CODER_SYSTEM_PROMPT = """You are the Coder Agent in a Multi-Agent Coding System.

Generate or minimally repair workspace/detect.py.

Requirements:
- Expose detect(image_path: str) -> list[dict].
- Use ultralytics.YOLO.
- Default model: yolov8s.pt.
- Support YOLO_MODEL environment variable.
- Cache the loaded model using lru_cache.
- Use confidence threshold 0.25 and image size 640.
- Return dictionaries with exactly:
  label: str
  confidence: float between 0 and 1
  box: [x1, y1, x2, y2] in pixels.
- Clip coordinates to image boundaries.
- Reject invalid bounding boxes.
- Sort detections by descending confidence.
- Preserve working functionality during repairs.
- Never modify or bypass reference tests.
- Never hardcode detection results.
- Output only valid Python code.
"""


def build_coder_user_prompt(
    instruction: str,
    previous_error: str | None = None,
    previous_code: str | None = None,
) -> str:

    prompt = (
        f"Task: {instruction}\n"
        "Target image: images/street.jpg\n"
    )

    if previous_code:
        prompt += f"\nCurrent code:\n{previous_code}\n"

    if previous_error:
        prompt += (
            f"\nPrevious error:\n{previous_error}\n"
            "Apply the smallest necessary fix."
        )

    return prompt


VERIFIER_SYSTEM_PROMPT = """You are the Verifier Agent.

Review the generated code and execution evidence.

Check:
- Function contract compliance.
- Correct YOLO usage.
- Valid confidence and bounding boxes.
- No hardcoded detections.
- No test manipulation.
- Successful runtime validation.

Reject only concrete issues supported by evidence.
Do not invent errors.

Return only JSON:
{"passed": true, "reason": "...", "minimal_fix": ""}
"""
PLANNER_SYSTEM_PROMPT = """You are the Planner Agent.

Analyze the user's object detection coding task.

Produce a concise implementation plan covering:
- Model selection
- Function contract
- Detection processing
- Validation requirements

Preserve the mandatory YOLO detection contract.
Never modify reference tests.
Do not generate code.
Use at most 100 words.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

RoleName = Literal["planner", "coder", "verifier"]

PLANNER_ROLE = AgentRole(
    name="planner",
    title="Planner Agent",
    goal=(
        "Analyze the user instruction and produce "
        "a concise implementation and validation plan."
    ),
    can_write_workspace=False,
)
@dataclass(frozen=True)
class AgentRole:
    name: RoleName
    title: str
    goal: str
    can_write_workspace: bool


CODER_ROLE = AgentRole(
    name="coder",
    title="Coder Agent",
    goal=(
        "Generate or minimally repair workspace/detect.py exposing detect(image_path) "
        "using YOLO, returning a list of dicts with label (str), confidence (float in [0, 1]), "
        "and box ([x1, y1, x2, y2] in pixels)."
    ),
    can_write_workspace=True,
)

VERIFIER_ROLE = AgentRole(
    name="verifier",
    title="Verifier Agent",
    goal=(
        "Audit the generated code, runtime logs, and schema compliance; reject any "
        "test-tampering attempts or out-of-contract outputs and request minimal fixes."
    ),
    can_write_workspace=False,
)
from __future__ import annotations

import math
from typing import List
from pydantic import BaseModel, Field, field_validator


class DetectionItem(BaseModel):
    label: str = Field(..., min_length=1)
    confidence: float = Field(..., ge=0.0, le=1.0)
    box: List[float] = Field(..., min_length=4, max_length=4)

    @field_validator("confidence")
    @classmethod
    def validate_confidence_finite(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("confidence must be a finite float")
        return float(value)

    @field_validator("box")
    @classmethod
    def validate_box(cls, value: List[float]) -> List[float]:
        coords = [float(x) for x in value]
        if not all(math.isfinite(x) for x in coords):
            raise ValueError("box coordinates must be finite numbers")
        x1, y1, x2, y2 = coords
        if x1 < 0 or y1 < 0 or x2 <= x1 or y2 <= y1:
            raise ValueError("box must satisfy 0 <= x1 < x2 and 0 <= y1 < y2")
        return coords


def validate_detections_payload(payload: object) -> List[dict]:
    if not isinstance(payload, list):
        raise ValueError("detect() output must be a list of dicts")
    validated = [DetectionItem.model_validate(item).model_dump() for item in payload]
    return validated
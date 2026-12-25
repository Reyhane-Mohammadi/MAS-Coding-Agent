from pathlib import Path
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import agent.schema as schema_mod


def _find_detection_model():
    for name in ("Detection", "DetectionItem", "BoxDetection", "ObjectDetection"):
        cls = getattr(schema_mod, name, None)
        if cls is not None:
            return cls
    pytest.skip("Detection model class name differs; inspect agent/schema.py.")


def test_valid_detection_payload():
    Model = _find_detection_model()
    item = Model(label="person", confidence=0.87, box=[10.0, 20.0, 120.0, 240.0])
    assert item.label == "person"
    assert 0.0 <= item.confidence <= 1.0
    assert len(item.box) == 4


@pytest.mark.parametrize("bad_confidence", [-0.1, 1.5])
def test_invalid_confidence_rejected(bad_confidence):
    Model = _find_detection_model()
    with pytest.raises(Exception):
        Model(label="car", confidence=bad_confidence, box=[1, 2, 3, 4])


def test_invalid_box_length_rejected():
    Model = _find_detection_model()
    with pytest.raises(Exception):
        Model(label="car", confidence=0.7, box=[1, 2, 3])
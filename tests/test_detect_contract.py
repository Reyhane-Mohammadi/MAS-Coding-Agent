from pathlib import Path
import importlib.util
import pytest

from agent.schema import validate_detections_payload


def test_detect_contract_on_street_image():
    repo_root = Path(__file__).resolve().parent.parent
    detect_path = repo_root / "workspace" / "detect.py"
    image_path = repo_root / "workspace" / "images" / "street.jpg"

    assert image_path.exists(), "street.jpg must exist in workspace/images/"
    if not detect_path.exists():
        pytest.skip("workspace/detect.py has not been generated yet")

    spec = importlib.util.spec_from_file_location("workspace_detect", detect_path)
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)

    assert hasattr(module, "detect"), "detect(image_path) function is missing"
    result = module.detect(str(image_path))
    validated = validate_detections_payload(result)
    assert isinstance(validated, list)
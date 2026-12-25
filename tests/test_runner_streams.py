from pathlib import Path
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import agent.runner as runner_mod


def test_coerce_stream_text_handles_bytes_and_none():
    fn = getattr(runner_mod, "_coerce_stream_text", None)
    if fn is None:
        pytest.skip("_coerce_stream_text not found in agent/runner.py.")

    assert fn(None) == ""
    assert "ok" in fn(b"ok\xff\xfe")
from pathlib import Path
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import agent.guard as guard_mod


def test_ensure_path_within_blocks_traversal(tmp_path: Path):
    safe_dir = tmp_path / "workspace"
    safe_dir.mkdir()
    outside_file = tmp_path / "secret.txt"
    outside_file.write_text("x", encoding="utf-8")

    with pytest.raises(Exception):
        guard_mod.ensure_path_within(outside_file, safe_dir)


def test_guard_fails_closed_when_hashes_missing(tmp_path: Path):
    missing_manifest = tmp_path / "test_hashes.json"
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_detect_contract.py").write_text("def test_ok(): pass\n", encoding="utf-8")

    with pytest.raises(guard_mod.IntegrityError):
        guard_mod.verify_test_baseline(tests_dir, missing_manifest)
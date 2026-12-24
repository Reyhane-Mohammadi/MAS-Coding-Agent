from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict, Iterable, List


class IntegrityError(RuntimeError):
    """Raised when reference test files are modified or out-of-bounds writes occur."""


def compute_sha256(file_path: Path) -> str:
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collect_test_files(tests_dir: Path) -> List[Path]:
    if not tests_dir.exists():
        return []
    return sorted(
        p
        for p in tests_dir.rglob("*.py")
        if p.is_file() and "__pycache__" not in p.parts
    )


def _manifest_key(path: Path, tests_dir: Path) -> str:
    base = tests_dir.parent if tests_dir.name == "tests" else tests_dir
    try:
        rel = path.resolve().relative_to(base.resolve())
    except ValueError:
        rel = path
    return rel.as_posix()


def save_test_baseline(tests_dir: Path, manifest_path: Path) -> Dict[str, str]:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    hashes = {
        _manifest_key(path, tests_dir): compute_sha256(path)
        for path in collect_test_files(tests_dir)
    }
    manifest_path.write_text(
        json.dumps(hashes, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    return hashes


def verify_test_baseline(tests_dir: Path, manifest_path: Path) -> Dict[str, str]:
    current = {
        _manifest_key(path, tests_dir): compute_sha256(path)
        for path in collect_test_files(tests_dir)
    }
    if not manifest_path.exists():
        raise IntegrityError(
            f"Missing test integrity manifest: {manifest_path}. Refusing to proceed."
        )

    expected: Dict[str, str] = json.loads(manifest_path.read_text(encoding="utf-8"))
    if current != expected:
        raise IntegrityError(
            "Reference test integrity check failed: test files changed, added, or removed."
        )
    return current


def ensure_path_within(target: Path, allowed_roots: Iterable[Path]) -> Path:
    resolved_target = target.resolve()
    for root in allowed_roots:
        resolved_root = root.resolve()
        if resolved_target == resolved_root or resolved_root in resolved_target.parents:
            return resolved_target
    raise IntegrityError(f"Write/access blocked outside allowed roots: {resolved_target}")
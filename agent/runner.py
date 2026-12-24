from __future__ import annotations

import json
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from agent.guard import IntegrityError, ensure_path_within, verify_test_baseline
from agent.schema import validate_detections_payload


@dataclass
class RunResult:
    command: List[str]
    returncode: int
    stdout: str
    stderr: str
    duration_sec: float
    timed_out: bool
    log_path: Path


def _coerce_stream_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def run_command_sandboxed(
    args: List[str],
    cwd: Path,
    logs_dir: Path,
    timeout_sec: int = 60,
    tests_dir: Optional[Path] = None,
    manifest_path: Optional[Path] = None,
) -> RunResult:
    logs_dir.mkdir(parents=True, exist_ok=True)
    if tests_dir is not None and manifest_path is not None:
        verify_test_baseline(tests_dir, manifest_path)

    started = time.perf_counter()
    timed_out = False
    try:
        proc = subprocess.run(
            args,
            cwd=str(cwd.resolve()),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
        )
        returncode = proc.returncode
        stdout = proc.stdout
        stderr = proc.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        returncode = 124
        stdout = _coerce_stream_text(exc.stdout)
        stderr = _coerce_stream_text(exc.stderr) + f"\n[TIMEOUT] Exceeded {timeout_sec}s"

    duration = round(time.perf_counter() - started, 3)
    ts = int(time.time())
    log_path = logs_dir / f"run_{ts}.json"
    ensure_path_within(log_path, [logs_dir])

    record = {
        "command": args,
        "returncode": returncode,
        "timed_out": timed_out,
        "duration_sec": duration,
        "stdout": stdout,
        "stderr": stderr,
    }
    log_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")

    if tests_dir is not None and manifest_path is not None:
        verify_test_baseline(tests_dir, manifest_path)

    return RunResult(
        command=args,
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
        duration_sec=duration,
        timed_out=timed_out,
        log_path=log_path,
    )


def verify_detect_module(detect_path: Path, image_path: Path, timeout_sec: int = 60) -> List[dict]:
    if not detect_path.exists():
        raise FileNotFoundError(f"Missing detect module: {detect_path}")
    if not image_path.exists():
        raise FileNotFoundError(f"Missing image file: {image_path}")

    code = (
        "import importlib.util, json, sys; "
        "spec = importlib.util.spec_from_file_location('detect_mod', sys.argv[1]); "
        "mod = importlib.util.module_from_spec(spec); "
        "spec.loader.exec_module(mod); "
        "res = mod.detect(sys.argv[2]); "
        "print(json.dumps(res))"
    )
    res = run_command_sandboxed(
        args=[sys.executable, "-c", code, str(detect_path), str(image_path)],
        cwd=detect_path.parent,
        logs_dir=detect_path.parent.parent / "artifacts" / "runs",
        timeout_sec=timeout_sec,
    )
    if res.timed_out or res.returncode != 0:
        raise RuntimeError(f"detect() execution failed:\n{res.stderr or res.stdout}")

    payload = json.loads(res.stdout.strip().splitlines()[-1])
    return validate_detections_payload(payload)
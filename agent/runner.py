
from __future__ import annotations

import json
import subprocess
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from agent.guard import (
    ensure_path_within,
    verify_test_baseline,
)
from agent.schema import validate_detections_payload


SANDBOX_IMAGE = "mas-sandbox:latest"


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
    timeout_sec: int = 120,
    tests_dir: Optional[Path] = None,
    manifest_path: Optional[Path] = None,
) -> RunResult:

    logs_dir.mkdir(parents=True, exist_ok=True)

    if tests_dir is not None and manifest_path is not None:
        verify_test_baseline(tests_dir, manifest_path)

    container_name = f"mas-run-{uuid.uuid4().hex[:12]}"

    command = [
        "docker", "run",
        "--rm",
        "--name", container_name,
        "--network", "none",
        "--read-only",
        "--tmpfs", "/tmp:rw,size=512m",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--memory", "4g",
        "--cpus", "2",
        "--pids-limit", "256",
        "--mount",
        f"type=bind,source={cwd.resolve()},target=/sandbox,readonly",
        "--workdir", "/sandbox",
        SANDBOX_IMAGE,
        *args,
    ]

    started = time.perf_counter()
    timed_out = False

    try:
        proc = subprocess.run(
            command,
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
        stderr = _coerce_stream_text(exc.stderr)

        stderr += f"\n[TIMEOUT] Exceeded {timeout_sec}s"

    finally:
        subprocess.run(
            ["docker", "rm", "-f", container_name],
            capture_output=True,
            timeout=30,
        )

    duration = round(time.perf_counter() - started, 3)

    log_path = logs_dir / f"run_{time.time_ns()}.json"

    ensure_path_within(log_path, [logs_dir])

    record = {
        "command": command,
        "returncode": returncode,
        "timed_out": timed_out,
        "duration_sec": duration,
        "stdout": stdout,
        "stderr": stderr,
    }

    log_path.write_text(
        json.dumps(record, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    if tests_dir is not None and manifest_path is not None:
        verify_test_baseline(tests_dir, manifest_path)

    return RunResult(
        command=command,
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
        duration_sec=duration,
        timed_out=timed_out,
        log_path=log_path,
    )


def verify_detect_module(
    detect_path: Path,
    image_path: Path,
    timeout_sec: int = 120,
) -> List[dict]:

    if not detect_path.exists():
        raise FileNotFoundError(detect_path)

    if not image_path.exists():
        raise FileNotFoundError(image_path)

    workspace = detect_path.parent.resolve()

    relative_image = image_path.resolve().relative_to(
        workspace
    ).as_posix()

    code = (
        "import json, sys; "
        "from detect import detect; "
        "result = detect(sys.argv[1]); "
        "print(json.dumps(result))"
    )

    result = run_command_sandboxed(
        args=[
            "python",
            "-c",
            code,
            f"/sandbox/{relative_image}",
        ],
        cwd=workspace,
        logs_dir=workspace.parent / "artifacts" / "runs",
        timeout_sec=timeout_sec,
    )

    if result.timed_out or result.returncode != 0:
        raise RuntimeError(
            f"Sandbox execution failed:\n"
            f"{result.stderr or result.stdout}"
        )

    lines = result.stdout.strip().splitlines()

    if not lines:
        raise ValueError("Sandbox returned no output")

    payload = json.loads(lines[-1])

    return validate_detections_payload(payload)

def verify_reference_tests(
    repo_root: Path,
    timeout_sec: int = 180,
) -> None:

    tests_dir = repo_root / "tests"
    manifest = repo_root / "artifacts/test_hashes.json"

    verify_test_baseline(tests_dir, manifest)

    detections = verify_detect_module(
        repo_root / "workspace/detect.py",
        repo_root / "workspace/images/street.jpg",
        timeout_sec=timeout_sec,
    )

    if not detections:
        raise RuntimeError("Reference image detection failed")

    verify_test_baseline(tests_dir, manifest)
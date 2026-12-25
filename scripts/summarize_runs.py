from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS_DIR = ROOT / "artifacts" / "runs"
LAST_REPORT = ROOT / "artifacts" / "last_run_report.md"
OUT_PATH = ROOT / "results" / "summary.md"


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    rows: list[str] = []

    if RUNS_DIR.exists():
        for path in sorted(RUNS_DIR.rglob("*")):
            if path.suffix == ".json":
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                except Exception:
                    continue
                status = data.get("status") or data.get("verdict") or "unknown"
                retries = data.get("retries", data.get("attempt", "-"))
                elapsed = data.get("elapsed_sec", data.get("duration_sec", "-"))
                rows.append(f"| `{path.name}` | {status} | {retries} | {elapsed} |")

    lines = [
        "# Execution Summary",
        "",
        f"- `artifacts/last_run_report.md` present: `{LAST_REPORT.exists()}`",
        f"- JSON run logs found: `{len(rows)}`",
        "",
    ]

    if rows:
        lines.extend([
            "| Run Log | Status | Retries | Elapsed (s) |",
            "| :--- | :--- | :--- | :--- |",
            *rows,
        ])
    else:
        lines.append("No structured JSON logs found under `artifacts/runs/`; inspect `artifacts/last_run_report.md` directly.")

    OUT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
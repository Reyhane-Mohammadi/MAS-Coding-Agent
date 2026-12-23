from __future__ import annotations

from pathlib import Path

from agent.loop import AgentRunSummary


def build_run_report(instruction: str, summary: AgentRunSummary) -> str:
    status_text = "موفق (PASS)" if summary.passed else "ناموفق (FAIL)"
    lines = [
        "# گزارش اجرای عامل کدنویسی (MAS Coding Agent)",
        "",
        f"- **وضعیت نهایی:** {status_text}",
        f"- **تعداد تلاش‌ها:** {summary.attempts}",
        f"- **تعداد اشیای تشخیص‌داده‌شده:** {summary.detections_count}",
        f"- **مسیر فایل تولیدشده:** `{summary.detect_path}`",
        f"- **آخرین خطا/یادداشت:** {summary.last_error or 'ندارد'}",
        "",
        "## دستور ورودی",
        instruction.strip(),
    ]
    return "\n".join(lines) + "\n"


def save_run_report(report_path: Path, instruction: str, summary: AgentRunSummary) -> Path:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    content = build_run_report(instruction, summary)
    report_path.write_text(content, encoding="utf-8")
    return report_path
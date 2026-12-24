# MAS-Coding-Agent

An autonomous multi-agent coding pipeline built for the **Multi-Agent Systems** course project (IASBS, Fall 1405).  
Given a natural-language instruction, the system generates and iteratively verifies `workspace/detect.py` exposing `detect(image_path)` for YOLO-based object detection, backed by deterministic schema validation, SHA-256 test-integrity checks, sandboxed subprocess execution, and Markdown run reports.

---

## Key Architecture

The project uses **centralized orchestration** rather than peer-to-peer agent messaging:

- **CLI (`agent/cli.py`)**: Parses arguments (`--instruction`, `--max-retries`, `--timeout`), loads `.env`, runs the loop, writes `artifacts/last_run_report.md`, and returns exit codes.
- **Orchestrator (`agent/loop.py`)**: Runs the bounded Coder → Execute/Validate → Verifier feedback loop, strips code fences, parses verifier JSON verdicts, and falls back to `DEFAULT_MODEL` (`qwen/qwen3.8-27b`) when `LLM_MODEL` is unset or empty.
- **Roles & Prompts (`agent/roles.py`, `agent/prompts.py`)**: Defines `CODER_ROLE` and `VERIFIER_ROLE` metadata and system/user prompts.
- **Sandboxed Runner (`agent/runner.py`)**: Executes `detect(image_path)` in a subprocess with timeout handling (`124`), safe stream coercion (`_coerce_stream_text`), and JSON logs under `artifacts/runs/`.
- **Schema Guard (`agent/schema.py`)**: Validates output items with Pydantic (`label`, `confidence`, `box` in `[x1, y1, x2, y2]`).
- **Integrity Guard (`agent/guard.py`)**: Computes SHA-256 hashes of `tests/*.py`, enforces path boundaries (`ensure_path_within`), and fails closed when `artifacts/test_hashes.json` is missing.
- **Reporter (`agent/reporter.py`)**: Builds and saves `artifacts/last_run_report.md`.

---

## Project Structure

```text
MAS-Coding-Agent/
├── agent/
│   ├── cli.py
│   ├── guard.py
│   ├── loop.py
│   ├── prompts.py
│   ├── reporter.py
│   ├── roles.py
│   ├── runner.py
│   └── schema.py
├── artifacts/
│   ├── last_run_report.md
│   ├── test_hashes.json
│   └── runs/
├── tests/
│   └── test_detect_contract.py
├── workspace/
│   ├── detect.py
│   └── images/
│       └── street.jpg
├── .env.example
├── .gitignore
└── README.md
```

---

## Setup & Configuration

1. **Create and activate a virtual environment** (Python 3.12 recommended):
   ```bash
   python -m venv .venv
   # Windows (PowerShell / CMD)
   .venv\Scripts\activate
   # Linux / macOS
   source .venv/bin/activate
   ```

2. **Install dependencies**:
   Install `groq`, `python-dotenv`, `pydantic`, `ultralytics`, and `pytest` (pin exact versions in a `requirements.txt` or `pyproject.toml` for strict reproducibility).

3. **Configure environment variables**:
   Copy `.env.example` to `.env` and set your credentials:
   ```env
   LLM_PROVIDER=groq
   LLM_MODEL=qwen/qwen3.8-27b
   LLM_API_KEY=your_groq_api_key_here
   SANDBOX_TIMEOUT_SEC=120
   MAX_RETRIES=3
   ```

---

## Usage

### Run the Coding Agent
```bash
python -m agent.cli --max-retries 3 --timeout 120
```

### Run Tests
```bash
python -m pytest -v
```

---

## Verification & Hardening Notes

- **Contract test**: `python -m pytest -v` passes (`tests/test_detect_contract.py`).
- **Audit hardening (`fix/audit-hardening`, merged into `main`)**:
  - Safer verifier JSON parsing and fence handling (`agent/loop.py`)
  - Fail-closed integrity check when `test_hashes.json` is missing (`agent/guard.py`)
  - Fallback to `qwen/qwen3.8-27b` on empty/missing `LLM_MODEL` (`agent/loop.py`)
  - Safe `bytes`/stream decoding on `TimeoutExpired` (`agent/runner.py`)
  - Test execution instructions in `README.md`

### Known Security Boundaries
- Generated code still executes in a host-level subprocess rather than a container/VM sandbox, so **manifest rewriting with fresh hashes** and **reading `LLM_API_KEY` from the environment** remain open architectural limitations.
- Never commit `.env`, API keys, or raw model weights (`*.pt`). Rotate keys if exposed in logs or screenshots.

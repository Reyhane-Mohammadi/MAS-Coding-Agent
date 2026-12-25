متأسفانه من دسترسی مستقیم به فایل‌های محلی روی سیستم تو یا مخزن گیت‌هاب ندارم که خودکار `README.md` را ویرایش کنم؛ ولی می‌توانی همین متن آماده را یک‌جا کپی کنی و کل محتوای `README.md` را در VS Code عوض کنی تا بدون هیچ علامت اشتباهی درست شود:

# Multi-Agent Coding Agent (`MAS-Coding-Agent`)

An autonomous multi-agent coding and verification pipeline developed for the **Multi-Agent Systems** course project (**IASBS**, Fall 1405, Dr. Afsharchi). Given a natural-language instruction, the system generates and iteratively verifies `workspace/detect.py` exposing `detect(image_path)` for YOLO-based object detection, backed by Pydantic schema validation, SHA-256 test-integrity checks, subprocess execution logs, and containerized Docker support—now merged into `main` from `feat/docker-sandbox` (PR #2).

---

## Architecture & Core Modules

```mermaid
flowchart TD
    A[User Instruction / CLI] --> B[Orchestrator - agent/loop.py]
    B --> C[Coder Agent - Generates workspace/detect.py]
    C --> D[Runner - agent/runner.py<br/>Subprocess & Timeout 124s]
    D --> E[Guard - agent/guard.py<br/>SHA-256 & Fail-Closed]
    E --> F[Pydantic Schema - agent/schema.py]
    F --> G[Verifier Agent<br/>JSON Verdict]
    G -->|Pass| H[Final Report & Artifacts<br/>artifacts/last_run_report.md]
    G -->|Fail & Retries Left| B
    subgraph Docker Sandbox
        D
        E
    end

```

The system uses **centralized orchestration** across a bounded **Coder -> Execute/Validate -> Verifier** feedback loop:

* **`agent/cli.py`**: Parses CLI arguments (`--instruction`, `--max-retries`, `--timeout`), loads `.env`, runs the orchestration loop, writes `artifacts/last_run_report.md`, and returns exit codes.
* **`agent/loop.py`**: Coordinates retries, strips code fences from generated outputs, parses verifier JSON verdicts, and falls back to `DEFAULT_MODEL` (`qwen/qwen3.8-27b`) when `LLM_MODEL` is unset or empty.
* **`agent/roles.py` & `agent/prompts.py`**: Defines `CODER_ROLE` and `VERIFIER_ROLE` metadata and prompt templates.
* **`agent/runner.py`**: Executes `detect(image_path)` in a subprocess with timeout handling (`124`), safe stream coercion (`_coerce_stream_text`), and structured run logs under `artifacts/runs/`.
* **`agent/schema.py`**: Validates detection items with Pydantic (`label`, `confidence`, and `box` as `[x1, y1, x2, y2]`).
* **`agent/guard.py`**: Enforces path boundaries (`ensure_path_within`) and checks `tests/*.py` against `artifacts/test_hashes.json` (failing closed if missing).
* **`agent/reporter.py`**: Builds and saves `artifacts/last_run_report.md`.

---

## Repository Structure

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
│   ├── runs/
│   ├── last_run_report.md
│   └── test_hashes.json
├── docs/
├── tests/
│   └── test_detect_contract.py
├── workspace/
│   ├── images/
│   ├── detect.py
│   └── yolov8n.pt
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── README.md
└── requirements.txt

```

---

## Setup & Configuration

### 1. Environment Variables

Copy `.env.example` to `.env` and configure your credentials and execution limits:

```env
LLM_PROVIDER=groq
LLM_MODEL=qwen/qwen3.8-27b
LLM_API_KEY=your_groq_api_key_here
SANDBOX_TIMEOUT_SEC=120
MAX_RETRIES=3

```

### 2. Local Python Setup

```bash
python -m venv .venv
# Windows (PowerShell / CMD)
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt

```

### 3. Docker Desktop & WSL2 (Windows)

Containerized support was developed on `feat/docker-sandbox` and merged into `main` using WSL2 and Docker Desktop (verified with Docker `29.10.2` and Docker Compose `v5.8.1`):

1. Install and enable WSL2 (`wsl --install`), then reboot if prompted.
2. Install **Docker Desktop** with the WSL2 backend enabled.
3. Verify the CLI:

```powershell
docker --version
docker compose version

```

---

## Usage

### Containerized Execution (Docker Compose)

```powershell
docker compose build
docker compose run --rm coding-agent python -m pytest -v
docker compose up

```

### Local Execution

```bash
python -m pytest -v
python -m agent.cli --max-retries 3 --timeout 120

```

---

## Verification, Hardening & Security Boundaries

* **Contract tests**: `tests/test_detect_contract.py` verifies the `detect(image_path)` contract via `pytest` (verified passing on `main` with Python `3.12.0` and `pytest 9.2.0`).
* **Hardening notes**: Safer verifier JSON/fence parsing (`agent/loop.py`), fail-closed `test_hashes.json` verification (`agent/guard.py`), fallback model handling, and safe stream decoding on timeout (`agent/runner.py`).
* **Repository hygiene**: Keep `.env`, API keys, report deliverables (such as `ReyhaneMohammadi-14044112-Agent.docx`), and duplicate weight files out of versioned commits; `.dockerignore` prevents bundling them into container images.
* **Open sandbox limits**: Confirm whether `LLM_API_KEY` is excluded from untrusted child environments and whether manifest tampering is checked against an in-memory baseline before claiming full isolation.


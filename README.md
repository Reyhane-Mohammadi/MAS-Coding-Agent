# MAS-Coding-Agent

Evidence-Gated Multi-Agent Pipeline for Autonomous Code Generation, Validation, and Repair

An autonomous multi-agent coding and verification system that generates and iteratively validates `workspace/detect.py` exposing `detect(image_path)` for YOLO-based object detection. Rather than trusting a language model's self-assessment, the pipeline enforces Pydantic schema contracts, fail-closed SHA-256 test-integrity checks, isolated subprocess execution logs, and containerized Docker sandbox support (merged into `main` via PR #2 from `feat/docker-sandbox`).

---

## Overview

`MAS-Coding-Agent` coordinates specialized roles around a bounded **Coder -> Execute/Validate -> Verifier** feedback loop. Given a natural-language instruction, the system synthesizes or repairs detection code, executes it under controlled boundaries, verifies output schemas and reference tests, and records structured artifacts for every run.

## Key Objectives

* Autonomous Python code generation and iterative repair for `workspace/detect.py`
* Evidence-gated acceptance backed by contract tests and subprocess exit/timeout signals
* Strict output schema enforcement via Pydantic (`label`, `confidence`, and `[x1, y1, x2, y2]` bounding boxes)
* Tamper-evident reference test protection using SHA-256 manifests and fail-closed guards
* Reproducible containerized execution via Docker and Docker Compose
* End-to-end traceability through run logs under `artifacts/runs/` and `artifacts/last_run_report.md`

---

## System Architecture

```mermaid
flowchart TD
    A[Instruction / CLI] --> B[Orchestrator<br/>agent/loop.py]
    B --> C[Coder Role<br/>agent/roles.py & prompts.py]
    C --> D[Workspace Target<br/>workspace/detect.py]
    D --> E[Subprocess Runner<br/>agent/runner.py]
    E --> F[Integrity Guard<br/>agent/guard.py]
    F --> G[Schema Validator<br/>agent/schema.py]
    G --> H[Verifier Role<br/>JSON Verdict]
    H -->|Pass| I[Artifacts & Report<br/>artifacts/last_run_report.md]
    H -->|Fail & Retries Left| B
    subgraph Sandbox
        E
        F
    end

```

### Core Components

| Component | Responsibility |
| --- | --- |
| **CLI Entrypoint (`agent/cli.py`)** | Parses `--instruction`, `--max-retries`, and `--timeout`, loads `.env`, invokes the orchestration loop, writes `artifacts/last_run_report.md`, and returns exit codes. |
| **Orchestrator (`agent/loop.py`)** | Manages bounded retry cycles, strips markdown code fences from model outputs, parses verifier JSON verdicts, and falls back to `DEFAULT_MODEL` (`qwen/qwen3.8-27b`) when `LLM_MODEL` is unset. |
| **Roles & Prompts (`agent/roles.py`, `agent/prompts.py`)** | Separates `CODER_ROLE` and `VERIFIER_ROLE` responsibilities and structured prompt templates. |
| **Subprocess Runner (`agent/runner.py`)** | Executes `detect(image_path)` in a child process with timeout handling (`124`), safe stream coercion (`_coerce_stream_text`), and run logs under `artifacts/runs/`. |
| **Schema Validator (`agent/schema.py`)** | Validates detection records using Pydantic models (`label`, `confidence`, and `box` coordinates). |
| **Integrity Guard (`agent/guard.py`)** | Enforces workspace path boundaries (`ensure_path_within`) and verifies `tests/*.py` against `artifacts/test_hashes.json` with fail-closed behavior. |
| **Reporter (`agent/reporter.py`)** | Compiles execution summaries and writes `artifacts/last_run_report.md`. |

---

## Technologies

* **Language & Runtime:** Python `3.12`
* **LLM Integration:** Groq API (`qwen/qwen3.8-27b` default fallback)
* **Vision & Validation:** Ultralytics YOLO (`workspace/yolov8n.pt`), Pydantic
* **Testing & Integrity:** `pytest`, SHA-256 manifests, JSON
* **Containerization & VCS:** Docker, Docker Compose, Git, GitHub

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

## Installation & Setup

### 1. Environment Configuration

Copy `.env.example` to `.env` and populate your provider credentials and limits:

```env
LLM_PROVIDER=groq
LLM_MODEL=qwen/qwen3.8-27b
LLM_API_KEY=your_groq_api_key_here
SANDBOX_TIMEOUT_SEC=120
MAX_RETRIES=3

```

### 2. Local Python Environment

```bash
python -m venv .venv
# Windows (PowerShell / CMD)
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt

```

### 3. Docker Desktop & WSL2

Containerized execution was integrated via `feat/docker-sandbox` (PR #2) and merged into `main` (verified with Docker `29.10.2` and Docker Compose `v5.8.1`):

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

## Verification & Hardening

* **Contract Testing:** `tests/test_detect_contract.py` validates the `detect(image_path)` interface and output structure via `pytest`.
* **Resilient Parsing & Fallbacks:** Defensive fence stripping, verifier JSON parsing, model fallback handling, and safe stream decoding on timeout.
* **Fail-Closed Guards:** Missing or mismatched `artifacts/test_hashes.json` entries block acceptance rather than degrading silently.
* **Repository Hygiene:** `.env`, secrets, local report deliverables, and duplicate weight artifacts are excluded from versioned commits and `.dockerignore` bundles.

---

## Discussion

Separating generation from schema validation, hash-checked test integrity, and structured run logging reduces silent regressions in LLM-assisted coding workflows. At the same time, multi-step verification and containerized execution add latency and orchestration overhead compared to single-shot generation, making the pipeline best suited for contract-critical tasks where auditability matters more than raw speed.

## Limitations

* Contract tests verify structural and behavioral expectations on reference inputs rather than exhaustive real-world lighting or occlusion coverage.
* Subprocess environment filtering for sensitive variables (such as `LLM_API_KEY`) and in-memory manifest baselines should be hardened further before adversarial multi-tenant deployment.
* Execution latency depends on external API availability, rate limits, and CPU/GPU inference hardware.
* Dependency ecosystems may emit upstream deprecation warnings (for example, `anyio` under newer `pytest` releases) without invalidating contract checks.

## Project Status

Core multi-agent orchestration, Pydantic schema validation, SHA-256 test-integrity guarding, execution logging, contract verification, and Docker Compose integration are merged into `main`.

---

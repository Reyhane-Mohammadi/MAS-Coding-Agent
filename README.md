# MAS-Coding-Agent

**Evidence-Gated Multi-Agent Pipeline for Autonomous Code Generation, Validation, and Repair**

An autonomous multi-agent coding and verification system that generates and iteratively validates `workspace/detect.py`, exposing `detect(image_path)` for YOLO-based object detection. Rather than trusting a language model's self-assessment, the pipeline enforces Pydantic schema contracts, fail-closed SHA-256 test-integrity checks, isolated subprocess execution, structured run logging, containerized Docker sandbox support, and automated run-log summarization.

---

## Overview

`MAS-Coding-Agent` coordinates specialized roles around a bounded **Coder → Execute/Validate → Verifier** feedback loop.

Given a natural-language instruction, the system generates or repairs detection code, executes it under controlled boundaries, validates output schemas and reference tests, and records structured artifacts for every run.

The system uses evidence-based acceptance: generated code is not accepted solely because the language model claims it is correct. Execution results, integrity checks, schema validation, and verifier decisions provide the evidence required for acceptance.

## Key Objectives

- Autonomous Python code generation and iterative repair for `workspace/detect.py`.
- Evidence-gated acceptance backed by contract tests and subprocess exit/timeout signals.
- Strict output schema enforcement using Pydantic (`label`, `confidence`, and `[x1, y1, x2, y2]` bounding boxes).
- Tamper-evident reference test protection using SHA-256 manifests and fail-closed guards.
- Controlled subprocess execution with timeout handling and structured run logs.
- Reproducible containerized execution using Docker and Docker Compose.
- Automated run-log aggregation and reporting.
- End-to-end traceability through `artifacts/runs/`, `artifacts/last_run_report.md`, and `results/summary.md`.

---

## System Architecture

The architecture separates code generation, execution, validation, verification, and reporting into specialized components.

```mermaid
flowchart TD
    A[Instruction / CLI] --> B[Orchestrator<br/>agent/loop.py]

    B --> F[Integrity Guard<br/>agent/guard.py]
    F -->|Integrity Passed| C[Coder Role<br/>agent/roles.py & prompts.py]

    C --> D[Workspace Target<br/>workspace/detect.py]
    D --> E[Subprocess Runner<br/>agent/runner.py]

    E --> G[Schema Validator<br/>agent/schema.py]
    G --> H[Verifier Role<br/>JSON Verdict]

    H -->|Pass| I[Reporter<br/>artifacts/last_run_report.md]
    H -->|Fail & Retries Left| B

    subgraph Execution Boundary
        E
    end

    E --> R[(JSON Run Logs<br/>artifacts/runs/)]

    R --> J[Run Summarizer<br/>scripts/summarize_runs.py]
    J --> K[Summary Table<br/>results/summary.md]
```

### Core Components

| Component | Responsibility |
|---|---|
| **CLI Entrypoint (`agent/cli.py`)** | Parses command-line arguments such as `--instruction`, `--max-retries`, and `--timeout`, loads `.env`, invokes the orchestration loop, writes `artifacts/last_run_report.md`, and returns execution exit codes. |
| **Orchestrator (`agent/loop.py`)** | Manages bounded retry cycles, coordinates specialized roles, handles model responses, strips Markdown code fences, parses verifier JSON verdicts, and falls back to `DEFAULT_MODEL` when `LLM_MODEL` is unset. |
| **Roles & Prompts (`agent/roles.py`, `agent/prompts.py`)** | Separates `CODER_ROLE` and `VERIFIER_ROLE` responsibilities through specialized roles and structured prompt templates. |
| **Subprocess Runner (`agent/runner.py`)** | Executes `detect(image_path)` in a child process with timeout handling (`124`), safe stream coercion (`_coerce_stream_text`), and structured JSON run logs under `artifacts/runs/`. |
| **Schema Validator (`agent/schema.py`)** | Validates detection records using Pydantic models, enforcing the expected `label`, `confidence`, and bounding-box structure. |
| **Integrity Guard (`agent/guard.py`)** | Enforces workspace path boundaries using `ensure_path_within` and verifies `tests/*.py` against `artifacts/test_hashes.json` with fail-closed behavior. |
| **Reporter (`agent/reporter.py`)** | Compiles execution summaries and writes the latest run report to `artifacts/last_run_report.md`. |
| **Run Summarizer (`scripts/summarize_runs.py`)** | Aggregates JSON execution logs under `artifacts/runs/`, including return codes, timeout information, and execution durations, into `results/summary.md`. |

---

## Technologies

| Category | Technologies |
|---|---|
| Language & Runtime | Python 3.12 |
| LLM Integration | Groq API |
| Default Model | `qwen/qwen3.8-27b` |
| Object Detection | Ultralytics YOLO |
| Model Weights | `workspace/yolov8n.pt` |
| Data Validation | Pydantic |
| Testing | pytest |
| Integrity Protection | SHA-256 manifests |
| Execution | Python subprocess |
| Containerization | Docker, Docker Compose |
| Version Control | Git, GitHub |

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
│
├── artifacts/
│   ├── runs/
│   ├── last_run_report.md
│   └── test_hashes.json
│
├── results/
│   └── summary.md
│
├── scripts/
│   └── summarize_runs.py
│
├── tests/
│   ├── test_detect_contract.py
│   ├── test_guard_integrity.py
│   ├── test_loop_helpers.py
│   ├── test_runner_streams.py
│   └── test_schema_validation.py
│
├── workspace/
│   ├── images/
│   ├── detect.py
│   └── yolov8n.pt
│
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

Clone the repository:

```bash
git clone https://github.com/Reyhane-Mohammadi/MAS-Coding-Agent.git
cd MAS-Coding-Agent
```

Create a `.env` file based on `.env.example` and configure your provider credentials and execution limits:

```env
LLM_PROVIDER=groq
LLM_MODEL=qwen/qwen3.8-27b
LLM_API_KEY=your_groq_api_key_here
SANDBOX_TIMEOUT_SEC=120
MAX_RETRIES=3
```

**Important:** Never commit your `.env` file or expose API credentials in the repository.

### 2. Local Python Environment

Create and activate a virtual environment:

```bash
python -m venv .venv
```

Windows (PowerShell / CMD):

```powershell
.venv\Scripts\activate
```

Linux / macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Docker Desktop & WSL2

Containerized execution was integrated through `feat/docker-sandbox` (PR #2) and merged into `main`.

The Docker environment was verified with Docker `29.10.2` and Docker Compose `v5.8.1`.

Check your installation:

```powershell
docker --version
docker compose version
```

---

## Usage

### 1. Containerized Execution (Docker Compose)

Build the Docker image:

```powershell
docker compose build
```

Run the test suite inside the container:

```powershell
docker compose run --rm coding-agent python -m pytest -v
```

Start the configured Docker Compose services:

```powershell
docker compose up
```

### 2. Local Execution

Run the test suite:

```bash
python -m pytest -v
```

Generate the run summary:

```bash
python scripts/summarize_runs.py
```

Run the coding agent:

```bash
python -m agent.cli --max-retries 3 --timeout 120
```

To provide a custom instruction, use the `--instruction` argument:

```bash
python -m agent.cli --instruction "Implement YOLO-based object detection in workspace/detect.py" --max-retries 3 --timeout 120
```

---

## Verification & Hardening

### 1. Unit & Contract Test Suite

The project test suite completed with the following recorded results:

**13 passed, 1 warning in 3.15s**

Test environment:

- Python `3.12.0`
- pytest `9.2.0`

The test suite covers the following areas:

| Test File | Coverage |
|---|---|
| `test_detect_contract.py` | Validates the `detect(image_path)` interface and output contract on reference street imagery. |
| `test_guard_integrity.py` | Tests path-traversal blocking through `ensure_path_within` and fail-closed behavior when test hashes are missing. |
| `test_loop_helpers.py` | Tests prompts, `DEFAULT_MODEL`, `AgentRunSummary`, `build_coder_user_prompt`, `run_coding_loop` signature/defaults, and blocking live Groq calls without API keys. |
| `test_runner_streams.py` | Tests safe stream text coercion for `bytes` and `None` inputs. |
| `test_schema_validation.py` | Validates detection payloads and rejects out-of-range confidence scores or invalid bounding-box lengths. |

These tests provide offline verification of important system contracts without requiring live external LLM API calls.

### 2. Run Log Summarization

The project includes an automated run-log summarization utility:

`scripts/summarize_runs.py`

It reads structured JSON execution logs from `artifacts/runs/` and generates a consolidated report at:

`results/summary.md`

The recorded summary contains four execution runs:

| Run | Duration | Status | Timeout |
|---|---:|---|---|
| Run 1 | 0.012s | Pass | No |
| Run 2 | 10.331s | Pass | No |
| Run 3 | 2.949s | Pass | No |
| Run 4 | 3.118s | Pass | No |

**Recorded results:** All four runs completed successfully without timeouts.

To regenerate the summary:

```bash
python scripts/summarize_runs.py
```

### 3. Resilient Parsing & Fallbacks

- Defensive Markdown code-fence stripping.
- Robust verifier JSON parsing.
- Default model fallback when `LLM_MODEL` is not configured.
- Safe subprocess stream decoding, including `bytes` and `None` values.
- Timeout handling and structured execution results.

### 4. Fail-Closed Integrity Guards

- Workspace path boundaries are enforced through `ensure_path_within`.
- Reference test files are verified against SHA-256 hashes.
- Missing or mismatched `artifacts/test_hashes.json` entries block acceptance rather than silently degrading.
- Test integrity is treated as a mandatory condition for trustworthy verification.

### 5. Repository Hygiene

- `.env` and sensitive credentials are excluded from version control.
- `.dockerignore` controls which files are included in Docker build contexts.
- Local reports and generated artifacts are handled separately from source code.
- Duplicate model-weight artifacts are avoided in versioned commits.

---

## Discussion

Separating code generation from schema validation, hash-checked test integrity, offline contract testing, and structured execution reporting reduces the risk of silent regressions in LLM-assisted coding workflows.

The multi-agent design introduces explicit responsibilities for code generation, execution, validation, and verification. This makes the pipeline more auditable than a single-shot code-generation approach.

Automated run-log summarization further improves observability by consolidating execution outcomes, return codes, timeouts, and durations into a single report.

However, multi-step verification and containerized execution introduce additional latency and orchestration overhead compared to single-shot generation. Consequently, the pipeline is particularly suitable for contract-critical coding tasks where auditability and verification matter more than raw generation speed.

---

## Limitations

- Unit and contract tests verify structural and behavioral expectations on reference inputs rather than exhaustive real-world lighting, occlusion, and environmental conditions.
- Offline tests do not establish the reliability of live external LLM API integration.
- Subprocess environment filtering for sensitive variables such as `LLM_API_KEY` and in-memory manifest baselines require further hardening before adversarial multi-tenant deployment.
- Execution latency depends on external API availability, rate limits, and CPU/GPU inference hardware.
- Docker containerization improves execution isolation, but additional security controls are necessary for hostile or untrusted code.
- Dependency ecosystems may emit upstream deprecation warnings (for example, `anyio` under newer `pytest` releases) without invalidating contract checks.

---

## Project Status

The project currently includes:

- Multi-agent orchestration with bounded code-generation and repair cycles.
- Specialized Coder and Verifier roles.
- Pydantic-based output schema validation.
- SHA-256 test-integrity protection and fail-closed guards.
- Isolated subprocess execution with timeout handling.
- Structured JSON execution logs.
- Automated run-log summarization through `results/summary.md`.
- An offline unit and contract test suite with 13 recorded passing tests.
- Docker and Docker Compose integration.
- End-to-end execution reporting and traceability.

Core orchestration, validation, integrity protection, execution logging, automated run summarization, and Docker Compose integration are maintained in the `main` branch.

---


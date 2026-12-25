
```markdown
# MAS-Coding-Agent

An autonomous multi-agent coding pipeline built for the **Multi-Agent Systems** course project (IASBS, Fall 1405).  
Given a natural-language instruction, the system generates and iteratively verifies `workspace/detect.py` exposing `detect(image_path)` for YOLO-based object detection, backed by deterministic schema validation, SHA-256 test-integrity checks, sandboxed execution, and Markdown run reports.

The core agent pipeline, integrity guards, and contract tests were originally authored for the course submission; containerized execution via **Docker (`feat/docker-sandbox`)** was subsequently added on top of the repository to provide reproducible, CPU-only sandboxed testing without downloading multi-gigabyte CUDA/NVIDIA packages.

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
├── docs/
├── tests/
│   └── test_detect_contract.py
├── workspace/
│   ├── detect.py
│   └── images/
│       └── street.jpg
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md

```

---

## Setup & Configuration

### Option A: Docker Sandbox (Recommended for Reproducible Testing)

1. Ensure Docker Desktop (WSL2 backend on Windows) is running and you are on `feat/docker-sandbox`.
2. Build the CPU-only image (`Dockerfile` installs CPU `torch`/`torchvision` before `requirements.txt` to avoid CUDA wheel bloat):
```bash
docker compose build

```


3. Run the contract test suite inside the container:
```bash
docker compose run --rm coding-agent python -m pytest -v

```



### Option B: Local Virtual Environment

1. **Create and activate a virtual environment** (Python 3.12 recommended):
```bash
python -m venv .venv
# Windows (PowerShell / CMD)
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

```


2. **Install dependencies**:
```bash
pip install -r requirements.txt

```


*(If `pip` pulls GPU/CUDA wheels on your machine, install CPU `torch` and `torchvision` from `https://download.pytorch.org/whl/cpu` first.)*
3. **Configure environment variables**:
Copy `.env.example` to `.env` and set your credentials (Groq communication uses the official HTTPS client; no manual SSL certificate generation is required):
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

### Run Tests (Host)

```bash
python -m pytest -v

```

### Run Tests (Docker Sandbox)

```bash
docker compose run --rm coding-agent python -m pytest -v

```

---

## Verification & Hardening Notes

* **Contract test**: `tests/test_detect_contract.py::test_detect_contract_on_street_image` passes both locally and inside the `coding-agent` container (`python -m pytest -v`). `workspace/images/street.jpg` is used strictly as a contract fixture (validating `label`, `confidence`, and `box` schema), not as a model-accuracy benchmark. Test files must remain unmodified.
* **Audit hardening (`fix/audit-hardening`, merged into `main`)**:
* Safer verifier JSON parsing and fence handling (`agent/loop.py`)
* Fail-closed integrity check when `test_hashes.json` is missing (`agent/guard.py`)
* Fallback to `qwen/qwen3.8-27b` on empty/missing `LLM_MODEL` (`agent/loop.py`)
* Safe `bytes`/stream decoding on `TimeoutExpired` (`agent/runner.py`)
* Test execution instructions in `README.md`


* **Container sandbox branch (`feat/docker-sandbox`)**:
* Added `Dockerfile`, `docker-compose.yml`, `.dockerignore`, and `requirements.txt` with CPU-only PyTorch installation.
* Verified clean repository hygiene (`.env`, `*.pt` weights, and local caches remain untracked/ignored).



### Known Security Boundaries

* Although Docker containerization is now available for test/sandbox runs (`feat/docker-sandbox`), full container isolation of every agent-generated execution step, **manifest rewriting with fresh hashes**, and **environment-based `LLM_API_KEY` handling** (env-var scrubbing in `runner.py` / in-memory baseline hash checks) remain important security items to verify before production use.
* Never commit `.env`, API keys, raw model weights (`*.pt`), or local `.docx` submissions. Rotate keys if exposed in logs or screenshots.

```

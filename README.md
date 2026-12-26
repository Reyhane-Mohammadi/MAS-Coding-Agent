
# MAS-Coding-Agent

**Evidence-Gated Multi-Agent System for Autonomous Code Generation, Validation, and Self-Repair**

An autonomous multi-agent coding system that transforms natural-language instructions into executable Python code, validates generated implementations, detects execution failures, and performs iterative self-repair without manual intervention.

The project focuses on generating a YOLO-based object detection module through a coordinated multi-agent architecture, supported by Docker-isolated execution, automated testing, structured validation, and execution reporting.

Developed as a final project for the Multi-Agent Systems course.

---

## 1. Project Objectives

- Autonomous code generation from natural-language instructions.
- Separation of planning, coding, and verification responsibilities.
- Controlled execution of generated Python code.
- Automated contract and reference testing.
- Error-driven code correction through bounded retry cycles.
- Protection of reference tests against unauthorized modification.
- Structured logging and experimental evaluation.
- Interactive demonstration through a Streamlit dashboard.

---

## 2. System Architecture

The system consists of three LLM-based roles and three supporting execution and validation components.

```mermaid
flowchart TD
    A[User Instruction] --> B[Planner Agent]
    B --> C[Coder Agent]
    C --> D[Generated Python Code]
    D --> E[Docker Sandbox]
    E --> F[Schema Validation]
    F --> G[Reference Tests]
    G --> H[Verifier Agent]
    H -->|Accepted| I[Reporter]
    E -->|Execution Failure| J[Error Feedback]
    F -->|Invalid Output| J
    G -->|Test Failure| J
    H -->|Rejected| J
    J --> K{Attempts Remaining?}
    K -->|Yes| C
    K -->|No| L[Failure Report]
    M[SHA-256 Integrity Guard] -.-> E
    M -.-> G
    I --> N[Execution Artifacts]
    L --> N
```

### Component Responsibilities

| Component | Responsibility |
|---|---|
| Planner | Analyzes the instruction and creates an implementation plan. |
| Coder | Generates Python code and repairs failed implementations. |
| Executor | Executes generated code inside an isolated Docker container. |
| Tester | Runs the protected reference test and validates execution results. |
| Verifier | Reviews generated code and validation evidence. |
| Reporter | Produces structured execution summaries and reports. |

The Planner, Coder, and Verifier use specialized LLM prompts. The Executor, Tester, and Reporter are deterministic supporting components.

---

## 3. Autonomous Workflow

1. Receive a natural-language instruction.
2. Verify reference test integrity.
3. Generate an implementation plan.
4. Generate the target Python module.
5. Check Python syntax.
6. Execute the generated module inside Docker.
7. Validate the detection output schema.
8. Execute the reference test.
9. Review the implementation and execution evidence.
10. Accept the implementation or return error feedback.
11. Repeat until successful or the maximum number of attempts is reached.
12. Produce an execution summary.

Acceptance depends on execution evidence and validation results rather than solely on the language model's assessment.

---

## 4. Object Detection Contract

The generated module is located at:

`workspace/detect.py`

It exposes the following interface:

```python
def detect(image_path: str) -> list[dict]:
    ...
```

Example output:

```json
[
  {
    "label": "car",
    "confidence": 0.89,
    "box": [120.0, 80.0, 340.0, 250.0]
  }
]
```

Each detection contains:

- `label`: Object class name.
- `confidence`: Confidence score between 0 and 1.
- `box`: Bounding box coordinates `[x1, y1, x2, y2]` in pixels.

The implementation uses YOLOv8s by default, model caching, bounding-box clipping, invalid-box filtering, and confidence-based sorting.

---

## 5. Technologies

| Category | Technology |
|---|---|
| Programming Language | Python 3.12 |
| LLM Provider | Groq API |
| Default LLM | qwen/qwen3.8-27b |
| Object Detection | Ultralytics YOLOv8s |
| Deep Learning | PyTorch |
| Data Validation | Pydantic |
| Automated Testing | pytest |
| Execution Isolation | Docker |
| Integrity Protection | SHA-256 |
| User Interface | Streamlit |
| Image Processing | OpenCV, Pillow |
| Data Analysis | Pandas |
| Version Control | Git and GitHub |

---

## 6. Repository Structure

```text
MAS-Coding-Agent/
|-- agent/
|   |-- cli.py
|   |-- guard.py
|   |-- loop.py
|   |-- prompts.py
|   |-- reporter.py
|   |-- roles.py
|   |-- runner.py
|   `-- schema.py
|
|-- artifacts/
|   |-- runs/
|   |-- last_run_report.md
|   `-- test_hashes.json
|
|-- docs/
|
|-- results/
|   |-- detections/
|   |-- model_comparison/
|   |-- from_scratch_experiment.json
|   |-- retry_experiment.json
|   `-- summary.md
|
|-- scripts/
|   |-- compare_models.py
|   |-- summarize_runs.py
|   |-- test_from_scratch.py
|   |-- test_retry_loop.py
|   |-- test_self_repair.py
|   `-- visualize_detections.py
|
|-- tests/
|   |-- test_detect_contract.py
|   |-- test_guard_integrity.py
|   |-- test_loop_helpers.py
|   |-- test_runner_streams.py
|   `-- test_schema_validation.py
|
|-- workspace/
|   |-- images/
|   |   `-- street.jpg
|   `-- detect.py
|
|-- dashboard.py
|-- Dockerfile
|-- Dockerfile.sandbox
|-- docker-compose.yml
|-- requirements.txt
|-- .env.example
|-- .dockerignore
|-- .gitignore
`-- README.md
```

---

## 7. Installation

### Prerequisites

- Python 3.12
- Git
- Docker Desktop or Docker Engine
- Groq API key
- Internet access for initial dependency and model downloads

### Clone the Repository

```bash
git clone https://github.com/Reyhane-Mohammadi/MAS-Coding-Agent.git
cd MAS-Coding-Agent
```

### Create a Virtual Environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
source .venv/bin/activate
```

### Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Configure Environment Variables

Create a `.env` file using `.env.example`.

```env
LLM_PROVIDER=groq
LLM_MODEL=qwen/qwen3.8-27b
LLM_API_KEY=your_groq_api_key_here
```

The configured LLM must be available through the Groq API.

Execution limits can be configured through CLI arguments or dashboard controls.

Never commit API keys or the `.env` file.

### Build the Execution Sandbox

Ensure Docker is running.

```bash
docker build -f Dockerfile.sandbox -t mas-sandbox:latest .
```

The sandbox image includes CPU-based PyTorch, Ultralytics, pytest, Pydantic, and pretrained YOLOv8s weights.

The model weights are downloaded during image construction, allowing network-disabled detection at runtime.

---

## 8. Running the Coding Agent

The orchestrator runs on the host machine and executes generated code inside the Docker sandbox.

```bash
python -m agent.cli --max-retries 3 --timeout 180
```

A custom instruction can also be provided:

```bash
python -m agent.cli --instruction "Create a YOLOv8s object detection module with a detect(image_path) function returning label, confidence and box." --max-retries 3 --timeout 180
```

The latest CLI execution report is saved to:

```text
artifacts/last_run_report.md
```

Structured sandbox logs are stored under:

```text
artifacts/runs/
```

The original Dockerfile and Docker Compose configuration are retained from an earlier project version. The recommended execution method for the current architecture is the host orchestrator with Dockerfile.sandbox.

---

## 9. Interactive Dashboard

The Streamlit dashboard provides a local interface for interacting with the coding agent and object detection module.

Start the dashboard:

```bash
python -m streamlit run dashboard.py --server.address 127.0.0.1
```

Open:

http://localhost:8501

### Dashboard Pages

| Page | Functionality |
|---|---|
| Overview | System architecture and capabilities. |
| Coding Agent | Natural-language instructions, execution logs, generated code, and reports. |
| Object Detection | Reference image or uploaded image detection, bounding boxes, statistics, and downloadable results. |
| Experiments | Recorded controlled retry experiment results. |

Object detection through the dashboard is executed inside the Docker sandbox.

The dashboard is intended for local, single-user demonstrations.

---

## 10. Automated Testing

### Host-Side Tests

Run the trusted unit tests without directly importing generated detection code:

```bash
python -m pytest -q --ignore=tests/test_detect_contract.py
```

### Sandboxed Reference Test

```bash
python -c "from pathlib import Path; from agent.runner import verify_reference_tests; print(verify_reference_tests(Path('.')).stdout)"
```

Recorded test results:

| Test Group | Result |
|---|---|
| Host-side unit tests | 12 passed |
| Sandboxed reference test | 1 passed |
| Total | 13 passed |

The test suite covers schema validation, path boundaries, integrity protection, response parsing, stream handling, and the detection contract.

---

## 11. Experimental Evaluation

Three experiments were conducted to evaluate the autonomous generation and repair capabilities.

### Experiment 1: Generation from Scratch

The existing detection module was temporarily removed before executing the coding agent.

```bash
python -m scripts.test_from_scratch
```

| Metric | Recorded Result |
|---|---|
| Initial detection module | Absent |
| Generated module | Present |
| Attempts | 1 |
| Detected objects | 19 |
| Execution time | 20.92 seconds |
| Reference test | Passed |
| Overall result | Success |

The original implementation was restored after the experiment.

### Experiment 2: Self-Repair

A controlled runtime error was introduced into the existing detection module.

```bash
python -m scripts.test_self_repair
```

| Metric | Recorded Result |
|---|---|
| Initial runtime failure | Confirmed |
| Repair attempts | 1 |
| Detected objects | 19 |
| Reference test | Passed |
| Overall result | Success |

The agent repaired the faulty implementation without manual code correction.

### Experiment 3: Controlled Retry

The first Coder response was intentionally replaced with faulty Python code to evaluate error feedback and iterative repair.

```bash
python -m scripts.test_retry_loop
```

| Metric | Recorded Result |
|---|---|
| Fault injection | Successful |
| Initial execution failure | Detected |
| Error feedback received | Yes |
| Attempts | 2 |
| Detected objects | 19 |
| Reference test | Passed |
| Overall result | Success |

The first failure was deliberately injected. Subsequent repair was performed through the actual LLM integration.

This experiment demonstrates the execution-error feedback mechanism rather than the natural failure rate of the LLM.

---

## 12. YOLO Model Comparison

YOLOv8n and YOLOv8s were evaluated using the same reference image and identical inference settings.

### Experimental Configuration

| Parameter | Value |
|---|---|
| Device | CPU |
| CPU threads | 2 |
| Image size | 640 |
| Confidence threshold | 0.25 |
| IoU threshold | 0.45 |
| Warm-up runs | 2 |
| Measured repetitions | 5 |

Run the comparison:

```bash
python -m scripts.compare_models
```

This experiment runs the pretrained models directly on the host, independently of the coding agent and Docker sandbox.

### Recorded Results

| Metric | YOLOv8n | YOLOv8s |
|---|---:|---:|
| Model size (MiB) | 6.25 | 21.54 |
| Detected objects | 14 | 19 |
| Unique classes | 4 | 4 |
| Average confidence | 59.94% | 59.16% |
| Mean prediction time | 41.2 ms | 101.2 ms |
| Timing standard deviation | 1.8 ms | 8.2 ms |

### Class Distribution

| Object Class | YOLOv8n | YOLOv8s |
|---|---:|---:|
| Car | 7 | 8 |
| Person | 5 | 8 |
| Truck | 1 | 2 |
| Bus | 1 | 0 |
| Traffic light | 0 | 1 |
| Total | 14 | 19 |

### Visual Comparison

| YOLOv8n | YOLOv8s |
|---|---|
| ![YOLOv8n](results/model_comparison/yolov8n.jpg) | ![YOLOv8s](results/model_comparison/yolov8s.jpg) |

### Discussion

YOLOv8s produced approximately 35.71% more detections on the reference image, while requiring approximately 2.46 times the mean prediction time.

YOLOv8s was selected as the default model because the additional detections were considered useful for this demonstration, despite the increased computational cost.

However, detection count and average confidence do not establish detection accuracy. Ground-truth annotations and a larger evaluation dataset would be required to calculate precision, recall, and mAP.

The complete comparison results are available under:

```text
results/model_comparison/
```

---

## 13. Execution Isolation and Integrity

The execution sandbox applies the following controls:

- Disabled container networking.
- Read-only container filesystem.
- Read-only mounted execution inputs.
- Non-root container user.
- Dropped Linux capabilities.
- No-new-privileges security option.
- CPU, memory, and process limits.
- Execution timeouts and container cleanup.
- Temporary staging of required execution files.
- Structured execution logging.

The host orchestrator does not pass its API credentials to the execution container.

Reference test integrity is checked using SHA-256 hashes stored in:

```text
artifacts/test_hashes.json
```

Missing or modified test files cause integrity verification to fail.

These controls improve isolation and test integrity but do not constitute a complete security boundary against all adversarial code.

---

## 14. Reporting

Execution logs can be aggregated using:

```bash
python scripts/summarize_runs.py
```

The consolidated summary is saved to:

```text
results/summary.md
```

Additional experimental artifacts include:

- Generation-from-scratch results.
- Controlled retry results.
- Model comparison CSV and JSON files.
- Annotated detection images.
- Structured sandbox execution logs.

---

## 15. Limitations

- The current implementation targets a specific object detection coding task rather than arbitrary software development.
- LLM roles share the same configured language model.
- Live generation depends on external API availability.
- Reference tests cannot guarantee correctness for every possible input.
- The model comparison uses a single reference image.
- Ground-truth detection accuracy was not measured.
- Docker isolation does not guarantee complete protection against malicious generated code.
- The integrity manifest uses file hashes that may be affected by line-ending changes.
- A failed generation run may leave an unsuccessful implementation in the workspace.
- Dependencies are not fully version-locked.
- The dashboard is intended for local, single-user operation.

---

## 16. Conclusion

MAS-Coding-Agent demonstrates an evidence-gated approach to autonomous code generation and iterative repair.

By combining specialized LLM roles with deterministic execution, schema validation, protected reference tests, and structured feedback, the system provides a reproducible experimental framework for studying multi-agent coding workflows.

The recorded experiments demonstrate successful generation from scratch, repair of an existing faulty implementation, and recovery from an intentionally injected execution failure.

The project emphasizes functional correctness, traceability, controlled execution, and experimental evaluation rather than relying solely on language model output.

---

## Author

**Reyhaneh Mohammadi**

M.Sc. Student in Artificial Intelligence

Institute for Advanced Studies in Basic Sciences (IASBS)

Multi-Agent Systems Course Project

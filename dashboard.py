
from __future__ import annotations

import contextlib
import io
import json
import tempfile
import time

from collections import Counter
from pathlib import Path

import pandas as pd
import streamlit as st

from PIL import Image, ImageDraw, ImageFont
from dotenv import load_dotenv

from agent.loop import run_coding_loop
from agent.runner import verify_detect_module


ROOT = Path(__file__).resolve().parent
DETECT_PATH = ROOT / "workspace/detect.py"
DEFAULT_IMAGE = ROOT / "workspace/images/street.jpg"

load_dotenv(ROOT / ".env")


st.set_page_config(
    page_title="MAS Coding Agent",
    page_icon="🤖",
    layout="wide",
)


DEFAULT_INSTRUCTION = (
    "Create detect.py with a detect(image_path) function "
    "using YOLOv8s. Return a list of dictionaries with "
    "label, confidence and box."
)


class LiveLogger(io.StringIO):

    def __init__(self, placeholder):
        super().__init__()
        self.placeholder = placeholder

    def write(self, text):
        result = super().write(text)

        self.placeholder.code(
            self.getvalue(),
            language="text",
        )

        return result


def draw_detections(image, detections):

    image = image.convert("RGB").copy()

    draw = ImageDraw.Draw(image)

    colors = [
        "#22C55E",
        "#38BDF8",
        "#F59E0B",
        "#EC4899",
        "#A78BFA",
        "#EF4444",
        "#14B8A6",
    ]

    classes = sorted({
        item["label"]
        for item in detections
    })

    class_colors = {
        label: colors[i % len(colors)]
        for i, label in enumerate(classes)
    }

    try:
        font = ImageFont.truetype(
            "arial.ttf",
            max(12, image.width // 85),
        )
    except OSError:
        font = ImageFont.load_default()

    for index, item in enumerate(detections, 1):

        x1, y1, x2, y2 = item["box"]

        color = class_colors[item["label"]]

        label = (
            f"{index}. {item['label']} "
            f"{item['confidence']:.0%}"
        )

        draw.rectangle(
            (x1, y1, x2, y2),
            outline=color,
            width=max(2, image.width // 450),
        )

        bounds = draw.textbbox(
            (0, 0),
            label,
            font=font,
        )

        text_width = bounds[2] - bounds[0]
        text_height = bounds[3] - bounds[1]

        text_y = max(
            0,
            y1 - text_height - 10,
        )

        draw.rectangle(
            (
                x1,
                text_y,
                x1 + text_width + 10,
                text_y + text_height + 10,
            ),
            fill=color,
        )

        draw.text(
            (x1 + 5, text_y + 3 - bounds[1]),
            label,
            font=font,
            fill="black",
        )

    return image


def run_detection(image):

    with tempfile.TemporaryDirectory(
        prefix="mas-upload-"
    ) as temp_dir:

        image_path = Path(temp_dir) / "input.png"

        image.convert("RGB").save(image_path)

        return verify_detect_module(
            DETECT_PATH,
            image_path,
            timeout_sec=180,
        )


def show_detection_results(image, detections):

    counts = Counter(
        item["label"]
        for item in detections
    )

    average_confidence = (
        sum(
            item["confidence"]
            for item in detections
        ) / len(detections)
        if detections
        else 0
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Detected Objects",
        len(detections),
    )

    col2.metric(
        "Object Classes",
        len(counts),
    )

    col3.metric(
        "Average Confidence",
        f"{average_confidence:.1%}",
    )

    left, right = st.columns(2)

    with left:
        st.subheader("Original Image")
        st.image(image, use_container_width=True)

    with right:
        st.subheader("Detection Results")

        annotated = draw_detections(
            image,
            detections,
        )

        st.image(
            annotated,
            use_container_width=True,
        )

    st.divider()

    chart_col, table_col = st.columns([1, 2])

    with chart_col:

        st.subheader("Object Distribution")

        if counts:
            chart_data = pd.DataFrame({
                "Object": list(counts.keys()),
                "Count": list(counts.values()),
            })

            st.bar_chart(
                chart_data.set_index("Object")
            )
        else:
            st.info("No objects detected.")

    with table_col:

        st.subheader("Detection Details")

        rows = []

        for index, item in enumerate(detections, 1):

            rows.append({
                "ID": index,
                "Label": item["label"],
                "Confidence": (
                    f"{item['confidence']:.2%}"
                ),
                "Bounding Box": str([
                    round(v, 2)
                    for v in item["box"]
                ]),
            })

        st.dataframe(
            pd.DataFrame(rows),
            use_container_width=True,
            hide_index=True,
        )

    image_buffer = io.BytesIO()

    annotated.save(
        image_buffer,
        format="PNG",
    )

    col1, col2 = st.columns(2)

    with col1:

        st.download_button(
            "Download Annotated Image",
            data=image_buffer.getvalue(),
            file_name="detected.png",
            mime="image/png",
        )

    with col2:

        st.download_button(
            "Download Detection JSON",
            data=json.dumps(
                detections,
                indent=2,
            ),
            file_name="detections.json",
            mime="application/json",
        )


# Sidebar

with st.sidebar:

    st.title("🤖 MAS Agent")

    st.caption(
        "Autonomous Multi-Agent Coding System"
    )

    st.divider()

    page = st.radio(
        "Navigation",
        [
            "Overview",
            "Coding Agent",
            "Object Detection",
            "Experiments",
        ],
    )

    st.divider()

    st.subheader("Configuration")

    max_retries = st.slider(
        "Maximum Attempts",
        min_value=1,
        max_value=5,
        value=3,
    )

    timeout = st.slider(
        "Sandbox Timeout (seconds)",
        min_value=60,
        max_value=300,
        value=180,
        step=30,
    )

    st.caption("Model: YOLOv8s")
    st.caption("Execution: Docker Sandbox")


# Overview

if page == "Overview":

    st.title("Multi-Agent Coding System")

    st.caption(
        "Autonomous code generation, execution, "
        "testing and self-repair."
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("LLM Agent Roles", 3)
    col2.metric("Detector", "YOLOv8s")
    col3.metric("Execution", "Docker")

    st.divider()

    st.subheader("System Architecture")

    st.markdown("""
    | Component | Responsibility |
    |---|---|
    | Planner | Task analysis and implementation planning |
    | Coder | Code generation and repair |
    | Executor | Isolated code execution |
    | Tester | Reference test validation |
    | Verifier | Code and result review |
    | Reporter | Execution summary |
    """)

    st.subheader("System Capabilities")

    st.success("Autonomous code generation")
    st.success("Docker-isolated execution")
    st.success("Automated reference testing")
    st.success("Error feedback and retry")
    st.success("Object detection visualization")

    if DEFAULT_IMAGE.exists():

        st.subheader("Reference Image")

        st.image(
            str(DEFAULT_IMAGE),
            use_container_width=True,
        )


# Coding Agent

elif page == "Coding Agent":

    st.title("Autonomous Coding Agent")

    instruction = st.text_area(
        "Natural Language Instruction",
        value=DEFAULT_INSTRUCTION,
        height=150,
    )

    if st.button(
        "Run Coding Agent",
        type="primary",
        disabled=not instruction.strip(),
    ):

        st.session_state.pop(
            "agent_result",
            None,
        )

        st.subheader("Live Agent Activity")

        placeholder = st.empty()

        logger = LiveLogger(placeholder)

        started = time.perf_counter()

        try:

            with st.spinner("Agents are working..."):

                with contextlib.redirect_stdout(
                    logger
                ):

                    summary = run_coding_loop(
                        instruction=instruction,
                        repo_root=ROOT,
                        max_retries=max_retries,
                        timeout_sec=timeout,
                    )

            duration = (
                time.perf_counter() - started
            )

            st.session_state["agent_result"] = {
                "passed": summary.passed,
                "attempts": summary.attempts,
                "detections": summary.detections_count,
                "duration": round(duration, 2),
                "error": summary.last_error,
                "logs": logger.getvalue(),
                "instruction": instruction,
                "code": (
                    DETECT_PATH.read_text(
                        encoding="utf-8"
                    )
                    if DETECT_PATH.exists()
                    else ""
                ),
            }

        except Exception as exc:

            st.error(str(exc))

    result = st.session_state.get("agent_result")

    if result:

        st.divider()

        if result["passed"]:
            st.success("Agent execution passed.")
        else:
            st.error("Agent execution failed.")

        a, b, c, d = st.columns(4)

        a.metric(
            "Status",
            "PASS" if result["passed"] else "FAIL",
        )

        b.metric(
            "Attempts",
            result["attempts"],
        )

        c.metric(
            "Detections",
            result["detections"],
        )

        d.metric(
            "Duration",
            f"{result['duration']}s",
        )

        if result["error"]:
            st.error(result["error"])

        with st.expander("Execution Logs"):
            st.code(
                result["logs"],
                language="text",
            )

        st.subheader("Generated Python Code")

        st.code(
            result["code"],
            language="python",
        )

        st.download_button(
            "Download Generated Code",
            data=result["code"],
            file_name="detect.py",
            mime="text/x-python",
        )

        report = {
            key: value
            for key, value in result.items()
            if key != "code"
        }

        st.download_button(
            "Download Agent Report",
            data=json.dumps(report, indent=2),
            file_name="agent_report.json",
            mime="application/json",
        )


# Object Detection

elif page == "Object Detection":

    st.title("YOLO Object Detection")

    source = st.radio(
        "Image Source",
        ["Reference Image", "Upload Image"],
        horizontal=True,
    )

    image = None

    if source == "Reference Image":

        if DEFAULT_IMAGE.exists():
            image = Image.open(
                DEFAULT_IMAGE
            ).convert("RGB")
        else:
            st.error("Reference image not found.")

    else:

        uploaded = st.file_uploader(
            "Upload an image",
            type=["jpg", "jpeg", "png", "webp"],
        )

        if uploaded is not None:

            try:
                image = Image.open(
                    uploaded
                ).convert("RGB")
            except Exception:
                st.error("Invalid image file.")

    if image is not None:

        if st.button(
            "Run Object Detection",
            type="primary",
        ):

            st.session_state.pop(
                "detection_result",
                None,
            )

            try:

                started = time.perf_counter()

                with st.spinner(
                    "Running detection inside Docker..."
                ):

                    detections = run_detection(image)

                duration = (
                    time.perf_counter() - started
                )

                st.session_state["detection_result"] = {
                    "image": image.copy(),
                    "detections": detections,
                    "duration": duration,
                }

            except Exception as exc:
                st.error(str(exc))

    result = st.session_state.get(
        "detection_result"
    )

    if result:

        st.caption(
            "Results from the last completed detection."
        )

        st.caption(
            f"Execution time: "
            f"{result['duration']:.2f} seconds"
        )

        show_detection_results(
            result["image"],
            result["detections"],
        )


# Experiments

elif page == "Experiments":

    st.title("Experimental Evaluation")

    retry_path = (
        ROOT / "results/retry_experiment.json"
    )

    if retry_path.exists():

        report = json.loads(
            retry_path.read_text(
                encoding="utf-8"
            )
        )

        st.subheader("Controlled Retry Experiment")

        if report["success"]:
            st.success("Retry experiment passed.")
        else:
            st.error("Retry experiment failed.")

        a, b, c = st.columns(3)

        a.metric(
            "Attempts",
            report["attempts"],
        )

        b.metric(
            "Detections",
            report["detections"],
        )

        c.metric(
            "Feedback Received",
            "Yes" if report["feedback_received"] else "No",
        )

        st.json(report)

        st.download_button(
            "Download Experiment Report",
            data=json.dumps(report, indent=2),
            file_name="retry_experiment.json",
            mime="application/json",
        )

    else:

        st.warning(
            "Run scripts.test_retry_loop first."
        )

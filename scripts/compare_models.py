
import json
import time
from pathlib import Path
from collections import Counter
from statistics import mean, stdev

import pandas as pd
import torch
from ultralytics import YOLO


ROOT = Path(__file__).resolve().parents[1]
IMAGE_PATH = ROOT / "workspace/images/street.jpg"
OUTPUT_DIR = ROOT / "results/model_comparison"

MODELS = [
    "yolov8n.pt",
    "yolov8s.pt",
]

REPETITIONS = 5


def predict(model):

    return model.predict(
        source=str(IMAGE_PATH),
        conf=0.25,
        iou=0.45,
        imgsz=640,
        device="cpu",
        verbose=False,
    )[0]


def evaluate_model(model_name):

    print(f"\n[Evaluation] Loading {model_name}...")

    model_path = ROOT / model_name

    model = YOLO(str(model_path))

    # Warm-up runs
    for _ in range(2):
        predict(model)

    durations = []

    for index in range(REPETITIONS):

        started = time.perf_counter()

        result = predict(model)

        duration = time.perf_counter() - started

        durations.append(duration)

        print(
            f"[Run {index + 1}/{REPETITIONS}] "
            f"{duration:.4f} seconds"
        )

    detections = []
    counts = Counter()

    for box in result.boxes:

        label = result.names[int(box.cls.item())]
        confidence = float(box.conf.item())

        counts[label] += 1

        detections.append({
            "label": label,
            "confidence": confidence,
            "box": box.xyxy[0].tolist(),
        })

    avg_confidence = (
        mean(
            item["confidence"]
            for item in detections
        )
        if detections
        else 0
    )

    result.save(
        filename=str(
            OUTPUT_DIR / f"{model_path.stem}.jpg"
        )
    )

    return {
        "model": model_name,
        "device": "CPU",
        "image_size": 640,
        "confidence_threshold": 0.25,
        "iou_threshold": 0.45,
        "repetitions": REPETITIONS,
        "model_size_mb": round(
            model_path.stat().st_size / (1024 ** 2),
            2,
        ),
        "detections": len(detections),
        "unique_classes": len(counts),
        "average_confidence_percent": round(
            avg_confidence * 100,
            2,
        ),
        "average_prediction_sec": round(
            mean(durations),
            4,
        ),
        "std_prediction_sec": round(
            stdev(durations),
            4,
        ),
        "class_distribution": dict(counts),
        "run_times_sec": durations,
        "detection_details": detections,
    }


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    torch.set_num_threads(2)

    results = [
        evaluate_model(model_name)
        for model_name in MODELS
    ]

    json_path = OUTPUT_DIR / "comparison.json"

    json_path.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    columns = [
        "model",
        "model_size_mb",
        "detections",
        "unique_classes",
        "average_confidence_percent",
        "average_prediction_sec",
        "std_prediction_sec",
    ]

    dataframe = pd.DataFrame(results)[columns]

    dataframe.to_csv(
        OUTPUT_DIR / "comparison.csv",
        index=False,
    )

    print("\n===== MODEL COMPARISON =====\n")

    print(dataframe.to_string(index=False))

    print("\n===== CLASS DISTRIBUTION =====")

    for result in results:

        print(
            result["model"],
            result["class_distribution"],
        )

    print(f"\nResults saved in: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()

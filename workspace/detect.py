
import os
from functools import lru_cache
from ultralytics import YOLO


@lru_cache(maxsize=2)
def load_model(model_name: str):
    return YOLO(model_name)


def detect(image_path: str) -> list[dict]:
    model_name = os.getenv("YOLO_MODEL", "yolov8s.pt")
    model = load_model(model_name)

    results = model.predict(
        source=image_path,
        conf=0.25,
        iou=0.45,
        imgsz=640,
        verbose=False
    )

    detections = []

    for result in results:
        if result.boxes is None:
            continue

        height, width = result.orig_shape

        for box in result.boxes:
            class_id = int(box.cls.item())
            confidence = float(box.conf.item())

            x1, y1, x2, y2 = box.xyxy[0].tolist()

            x1 = max(0.0, min(float(x1), width))
            y1 = max(0.0, min(float(y1), height))
            x2 = max(0.0, min(float(x2), width))
            y2 = max(0.0, min(float(y2), height))

            if x1 >= x2 or y1 >= y2:
                continue

            detections.append({
                "label": model.names[class_id],
                "confidence": confidence,
                "box": [x1, y1, x2, y2]
            })

    return sorted(
        detections,
        key=lambda item: item["confidence"],
        reverse=True
    )

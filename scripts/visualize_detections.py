
import argparse
import json
from pathlib import Path
from collections import Counter

import cv2

from workspace.detect import detect


COLORS = {
    "person": (255, 100, 0),
    "car": (0, 180, 0),
    "truck": (0, 140, 255),
    "bus": (180, 0, 180),
    "bicycle": (255, 180, 0),
    "motorcycle": (0, 0, 255),
    "traffic light": (0, 180, 220),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--image",
        default="workspace/images/street.jpg"
    )
    args = parser.parse_args()

    image = cv2.imread(args.image)

    if image is None:
        raise ValueError("Cannot read image")

    detections = detect(args.image)
    counts = Counter()

    # Enlarge image for better readability
    scale = max(1.0, 1600 / image.shape[1])

    image = cv2.resize(
        image, None,
        fx=scale,
        fy=scale,
        interpolation=cv2.INTER_CUBIC
    )

    for index, item in enumerate(detections, start=1):
        label = item["label"]
        confidence = item["confidence"]

        x1, y1, x2, y2 = [
            int(v * scale) for v in item["box"]
        ]

        counts[label] += 1
        color = COLORS.get(label, (130, 130, 130))

        cv2.rectangle(
            image, (x1, y1), (x2, y2), color, 2
        )

        # Compact numbered label
        text = str(index)

        (tw, th), _ = cv2.getTextSize(
            text,
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            1
        )

        top = max(0, y1 - th - 8)

        cv2.rectangle(
            image,
            (x1, top),
            (x1 + tw + 10, top + th + 8),
            color,
            -1
        )

        cv2.putText(
            image,
            text,
            (x1 + 5, top + th + 4),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (255, 255, 255),
            1,
            cv2.LINE_AA
        )

        item["id"] = index

    output_dir = Path("results/detections")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Create a separate information panel
    height, width = image.shape[:2]
    panel_width = 400
    panel_height = max(
        height, 120 + len(detections) * 28
    )

    import numpy as np

    canvas = np.full(
        (panel_height, width + panel_width, 3),
        245,
        dtype=np.uint8
    )

    canvas[:height, :width] = image

    cv2.putText(
        canvas,
        "DETECTION RESULTS",
        (width + 20, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8, (30, 30, 30), 2
    )

    cv2.putText(
        canvas,
        f"Total objects: {len(detections)}",
        (width + 20, 70),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6, (50, 50, 50), 1
    )

    for index, item in enumerate(detections):
        y = 110 + index * 28
        color = COLORS.get(
            item["label"], (130, 130, 130)
        )

        cv2.rectangle(
            canvas,
            (width + 20, y - 14),
            (width + 35, y),
            color, -1
        )

        text = (
            f"#{item['id']}  {item['label']}  "
            f"{item['confidence']:.1%}"
        )

        cv2.putText(
            canvas,
            text,
            (width + 45, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55, (30, 30, 30), 1,
            cv2.LINE_AA
        )

    output_image = output_dir / "detected.jpg"

    if not cv2.imwrite(str(output_image), canvas):
        raise RuntimeError("Cannot save output image")

    report = {
        "total_objects": len(detections),
        "object_counts": dict(counts),
        "detections": detections
    }

    (output_dir / "report.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print(f"Total objects: {len(detections)}")

    for label, count in counts.most_common():
        print(f"{label}: {count}")

    print(f"Saved image: {output_image}")


if __name__ == "__main__":
    main()

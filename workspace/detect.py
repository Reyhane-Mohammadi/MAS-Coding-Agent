from ultralytics import YOLO


def detect(image_path: str) -> list[dict]:
    model = YOLO("yolov8n.pt")
    results = model.predict(image_path, verbose=False)
    
    detections = []
    for result in results:
        boxes = result.boxes
        if boxes is None:
            continue
        for i in range(len(boxes)):
            # Get class name
            class_id = int(boxes.cls[i].item())
            label = model.names[class_id]
            
            # Get confidence
            confidence = float(boxes.conf[i].item())
            
            # Get box coordinates [x1, y1, x2, y2]
            x1, y1, x2, y2 = boxes.xyxy[i].tolist()
            
            # Ensure coordinates are within image bounds and valid
            x1 = max(0.0, float(x1))
            y1 = max(0.0, float(y1))
            x2 = float(x2)
            y2 = float(y2)
            
            # Ensure x1 < x2 and y1 < y2
            if x1 >= x2 or y1 >= y2:
                continue
            
            detections.append({
                "label": label,
                "confidence": confidence,
                "box": [x1, y1, x2, y2]
            })
    
    return detections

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
            xyxy = boxes.xyxy[i].cpu().numpy()
            x1, y1, x2, y2 = xyxy
            # Clamp to image dimensions
            img_h, img_w = result.orig_shape
            x1 = max(0.0, min(float(x1), float(img_w)))
            y1 = max(0.0, min(float(y1), float(img_h)))
            x2 = max(0.0, min(float(x2), float(img_w)))
            y2 = max(0.0, min(float(y2), float(img_h)))
            
            # Ensure x1 < x2 and y1 < y2
            if x1 >= x2:
                x1, x2 = x2, x1
            if y1 >= y2:
                y1, y2 = y2, y1
            
            # If still invalid, skip
            if x1 >= x2 or y1 >= y2:
                continue
            
            conf = float(boxes.conf[i].cpu().numpy())
            conf = max(0.0, min(1.0, conf))
            
            cls_id = int(boxes.cls[i].cpu().numpy())
            label = result.names[cls_id]
            
            detections.append({
                "label": str(label),
                "confidence": conf,
                "box": [float(x1), float(y1), float(x2), float(y2)]
            })
    
    return detections

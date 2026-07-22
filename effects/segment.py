"""분신술 효과용 사람 마스크 - YOLOv8n-seg (COCO 'person')."""
import cv2
import numpy as np
from ultralytics import YOLO

YOLO_SEG_MODEL_PATH = "yolov8n-seg.pt"  # 없으면 ultralytics가 최초 실행 시 자동 다운로드


class YoloSegmenter:
    """COCO 'person' 인스턴스 중 가장 큰 것 하나를 마스크로 사용."""

    def __init__(self, model_path=YOLO_SEG_MODEL_PATH):
        self._model = YOLO(model_path)

    def mask(self, frame_bgr):
        h, w = frame_bgr.shape[:2]
        r = self._model.predict(frame_bgr, classes=[0], verbose=False)[0]
        if r.masks is None:
            return np.zeros((h, w), dtype=np.uint8)
        areas = (r.boxes.xywh[:, 2] * r.boxes.xywh[:, 3]).cpu().numpy()
        best = int(areas.argmax())
        m = r.masks.data[best].cpu().numpy()
        m = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)
        return np.where(m > 0.5, 255, 0).astype(np.uint8)

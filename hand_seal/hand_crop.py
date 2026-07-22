"""YOLO pose(YOLOv8-pose, COCO 17-keypoint)의 손목 위치로 두 손 영역을 크롭.
MediaPipe 손 landmark 검출과 완전히 독립적인 모델이라, 손가락이 겹쳐서 MediaPipe가
손을 놓쳐도 손목만 보이면 크롭 가능 - collect.py/recognize.py의 이미지 학습·분류 입력용."""
from ultralytics import YOLO

# COCO-17 keypoint 인덱스
_LEFT_SHOULDER, _RIGHT_SHOULDER = 5, 6
_LEFT_WRIST, _RIGHT_WRIST = 9, 10
_MIN_CONF = 0.3


def _wrist_box(xy, conf, w, h, pad_ratio=1.0):
    """xy/conf: 인덱스 17개짜리 keypoint 좌표/신뢰도 리스트.
    손목을 하나도 못 잡으면 None. 손목 하나만 잡히면 최소 크기(120px) 박스로 대체."""
    wrists = [xy[i] for i in (_LEFT_WRIST, _RIGHT_WRIST) if conf[i] >= _MIN_CONF]
    if not wrists:
        return None

    xs = [p[0] for p in wrists]
    ys = [p[1] for p in wrists]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)

    shoulder_span = 0.0
    if conf[_LEFT_SHOULDER] >= _MIN_CONF and conf[_RIGHT_SHOULDER] >= _MIN_CONF:
        (lx, ly), (rx, ry) = xy[_LEFT_SHOULDER], xy[_RIGHT_SHOULDER]
        shoulder_span = ((lx - rx) ** 2 + (ly - ry) ** 2) ** 0.5

    # 손목 한쪽만 보이거나 두 손목이 붙어있으면 span이 0에 가까워지니, 어깨너비/최소값으로 하한선을 둠
    span = max(x1 - x0, y1 - y0, shoulder_span, 120)
    half = span / 2 * (1 + pad_ratio)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return (
        max(0, int(cx - half)),
        max(0, int(cy - half)),
        min(w, int(cx + half)),
        min(h, int(cy + half)),
    )


class HandCropper:
    def __init__(self, pad_ratio=1.0):
        self._model = YOLO("yolov8n-pose.pt")  # 사전학습 COCO pose - 별도 학습 불필요
        self._pad_ratio = pad_ratio

    def crop_box(self, frame_bgr):
        """(x0, y0, x1, y1) 픽셀 박스. 사람/손목을 못 찾으면 None."""
        h, w = frame_bgr.shape[:2]
        result = self._model.predict(frame_bgr, verbose=False)[0]
        if result.keypoints is None or len(result.keypoints.xy) == 0:
            return None

        xy = result.keypoints.xy[0].tolist()  # 가장 먼저 검출된 사람 1명만 사용
        conf = result.keypoints.conf[0].tolist() if result.keypoints.conf is not None else [1.0] * len(xy)
        return _wrist_box(xy, conf, w, h, self._pad_ratio)

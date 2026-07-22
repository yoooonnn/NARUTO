import os
import time
import urllib.request
from types import SimpleNamespace

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_tasks
from mediapipe.tasks.python import vision

NUM_LANDMARKS = 21
MAX_HANDS = 2
FEATURE_LEN = NUM_LANDMARKS * 2 * MAX_HANDS  # 84

# mediapipe 최신 버전은 legacy mp.solutions API를 제거하고 Tasks API만 제공
_MODEL_PATH = os.path.join(os.path.dirname(__file__), "hand_landmarker.task")
_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)

# 공식 21-landmark 손 골격 연결 (mp.solutions.hands.HAND_CONNECTIONS와 동일한 인덱스 쌍)
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17),
]

# 화면 표시용 - 왼손/오른손 구분 색상 (BGR). 인식 성능과는 무관, 분류기는 색이 아니라 좌표만 봄
_HAND_COLORS = {"Left": (0, 255, 0), "Right": (0, 0, 255)}


def _ensure_model():
    if not os.path.exists(_MODEL_PATH):
        print(f"모델 다운로드 중: {_MODEL_URL}")
        urllib.request.urlretrieve(_MODEL_URL, _MODEL_PATH)


_HANDEDNESS_FLIP = {"Left": "Right", "Right": "Left"}


def _fix_handedness(handedness):
    """화면 표시용으로 프레임을 좌우 반전(cv2.flip)한 뒤 감지를 돌리면 MediaPipe가
    보는 손이 실제 왼/오른손과 반대로 나오므로, 라벨을 다시 뒤집어 실제 손과 맞춤."""
    return [
        [SimpleNamespace(category_name=_HANDEDNESS_FLIP[cat.category_name]) for cat in per_hand]
        for per_hand in handedness
    ]


class HandPoseDetector:
    def __init__(self, max_hands=MAX_HANDS, min_detection_confidence=0.2, min_tracking_confidence=0.2):
        _ensure_model()
        options = vision.HandLandmarkerOptions(
            base_options=mp_tasks.BaseOptions(model_asset_path=_MODEL_PATH),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=max_hands,
            min_hand_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        self._detector = vision.HandLandmarker.create_from_options(options)

    def process(self, frame_rgb):
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
        result = self._detector.detect_for_video(mp_image, int(time.time() * 1000))
        result.handedness = _fix_handedness(result.handedness)
        return result

    def draw(self, frame_bgr, result):
        return draw_hands(frame_bgr, result)


def draw_hands(frame_bgr, result):
    """result: .hand_landmarks/.handedness가 있는 어떤 객체든 (HandLandmarkerResult 아니어도 됨)."""
    h, w = frame_bgr.shape[:2]
    for hand, handedness in zip(result.hand_landmarks, result.handedness):
        color = _HAND_COLORS[handedness[0].category_name]
        pts = [(int(p.x * w), int(p.y * h)) for p in hand]
        for a, b in HAND_CONNECTIONS:
            cv2.line(frame_bgr, pts[a], pts[b], color, 2)
        for x, y in pts:
            cv2.circle(frame_bgr, (x, y), 3, color, -1)
    return frame_bgr


def _normalize(hand):
    pts = np.array([[p.x, p.y] for p in hand])  # (21, 2)
    pts = pts - pts[0]  # 손목 기준 이동
    scale = np.linalg.norm(pts[9]) or 1.0  # 손목 -> 중지 MCP 거리로 스케일 정규화
    return (pts / scale).flatten()  # (42,)


def _slotted_feature(hands, handedness):
    """Left/Right handedness로 고정된 슬롯(0=Left, 1=Right)에 채운 고정 길이(84) 벡터.
    x좌표 정렬은 인印을 맺을 때 손이 교차하면 슬롯이 뒤바뀌어 같은 인이 다른 벡터로 찍히는
    문제가 있어, mediapipe가 제공하는 handedness 라벨로 대체함.
    """
    feature = np.zeros(FEATURE_LEN)
    if not hands:
        return feature

    slot_size = NUM_LANDMARKS * 2
    for hand, hd in zip(hands, handedness):
        slot = 0 if hd[0].category_name == "Left" else 1
        feature[slot * slot_size:(slot + 1) * slot_size] = _normalize(hand)
    return feature


def landmarks_to_feature(result):
    """hand_landmarks(이미지 정규화 좌표) 기반 84차원 벡터."""
    return _slotted_feature(result.hand_landmarks, result.handedness)


def world_landmarks_to_feature(result):
    """hand_world_landmarks(실세계 좌표, 단위 m) 기반 84차원 벡터.
    카메라와의 거리/각도 영향을 덜 받아 landmarks_to_feature보다 안정적일 것으로 기대."""
    return _slotted_feature(result.hand_world_landmarks, result.handedness)


def hands_bbox(result, w, h, pad_ratio=1.5):
    """검출된 손(들)의 landmark를 합쳐 하나의 패딩된 픽셀 박스로 반환.
    한쪽 손만 잡혀도 넉넉히 패딩해서 옆에 있을 다른 손까지 포함하도록 함.
    손이 하나도 없으면 None."""
    points = [p for hand in result.hand_landmarks for p in hand]
    if not points:
        return None
    xs = [p.x for p in points]
    ys = [p.y for p in points]
    x0, x1 = min(xs) * w, max(xs) * w
    y0, y1 = min(ys) * h, max(ys) * h
    pad_x, pad_y = (x1 - x0) * pad_ratio, (y1 - y0) * pad_ratio
    return (
        max(0, int(x0 - pad_x)),
        max(0, int(y0 - pad_y)),
        min(w, int(x1 + pad_x)),
        min(h, int(y1 + pad_y)),
    )

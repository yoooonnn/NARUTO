"""호화구 효과 - 블렌더로 렌더한 검은 배경 불 PNG 시퀀스(effects/fire/fire_0001.png~)를
입 위치에 밝기 더하기(additive)로 합성. 입 위치는 YOLOv8-pose(COCO 17-keypoint)의 코/어깨로 잡는다.

additive 합성: 결과 = 화면 + 불. 검정(0)은 더해도 그대로라 알파 채널 없이도 배경이 사라지고,
밝은 불꽃만 화면을 밝힌다(빛을 내는 불/폭발 이펙트의 표준 방식). cv2.add는 255에서 멈춘다(saturate) -
numpy의 uint8 '+'는 255를 넘으면 0부터 다시 돌아서(wrap) 밝은 곳이 오히려 까맣게 된다."""
import glob
import os

import cv2
import numpy as np
from ultralytics import YOLO

FIRE_DIR = os.path.join(os.path.dirname(__file__), "fire")
FIRE_DURATION_SEC = 2.5  # PNG 전체를 이 시간에 맞춰 재생 (75장이면 30fps)
LOAD_SIZE = 512  # 1024px 75장 = 236MB -> 512px로 한 번 줄여 59MB. 화면엔 어차피 ~500px 안팎으로 그림
FIRE_SCALE = 1.7  # PNG 한 변 = 어깨너비 x 이 값. 불덩이 최대 지름이 PNG의 ~60%라 불 ≈ 어깨너비
MOUTH_DROP = 0.12  # 입 y = 코 y + 어깨너비 x 이 값 ("코보다 조금 아래")
DEFAULT_SHOULDER = 250  # 어깨를 한 번도 못 잡았을 때 쓰는 어깨너비(px, 1280x720 기준)
LOCATE_EVERY = 3  # pose 모델은 N번 호출에 한 번만 (프레임당 ~20ms라 매번 돌리면 FPS가 크게 떨어짐)
POSE_MODEL_PATH = "yolov8n-pose.pt"

_NOSE, _LEFT_SHOULDER, _RIGHT_SHOULDER = 0, 5, 6  # COCO-17 keypoint 인덱스
_MIN_CONF = 0.3


def load_frames(folder=FIRE_DIR, size=LOAD_SIZE):
    """fire_*.png를 이름순으로 한 번만 읽어 size x size로 줄인 BGR 리스트. 폴더가 비었으면 임시 불."""
    paths = sorted(glob.glob(os.path.join(folder, "fire_*.png")))
    frames = [cv2.imread(p, cv2.IMREAD_COLOR) for p in paths]  # 알파가 있어도 버림 - 밝기만 쓴다
    frames = [cv2.resize(f, (size, size), interpolation=cv2.INTER_AREA) for f in frames if f is not None]
    if not frames:
        print(f"불 PNG가 없어 임시 불을 씁니다: {folder}")
        frames = _placeholder_frames(size)
    return frames


def _placeholder_frames(size, n=30):
    """PNG가 없을 때 쓰는 임시 불: 주황 동심원이 커졌다가 끝에서 어두워지며 사라진다."""
    frames = []
    for i in range(n):
        t = i / (n - 1)
        r = int(size * 0.3 * min(1.0, t * 2))
        fade = 1 - max(0.0, t - 0.7) / 0.3
        img = np.zeros((size, size, 3), np.uint8)
        for rr, color in ((r, (0, 80, 255)), (r * 2 // 3, (0, 180, 255)), (r // 3, (180, 255, 255))):
            if rr > 0:
                cv2.circle(img, (size // 2, size // 2), rr, [int(c * fade) for c in color], -1)
        frames.append(cv2.GaussianBlur(img, (0, 0), size / 40))
    return frames


def add_sprite(frame, sprite, cx, cy):
    """sprite 중심을 (cx, cy)에 두고 밝기를 더한다(frame을 직접 수정). 화면과 겹치는 부분만 계산해서,
    일부/전부가 화면 밖이어도 오류 없이 보이는 만큼만 그린다."""
    h, w = frame.shape[:2]
    sh, sw = sprite.shape[:2]
    x0, y0 = int(cx) - sw // 2, int(cy) - sh // 2  # sprite 왼쪽 위의 화면 좌표 (음수 가능)
    fx0, fy0 = max(x0, 0), max(y0, 0)
    fx1, fy1 = min(x0 + sw, w), min(y0 + sh, h)
    if fx0 >= fx1 or fy0 >= fy1:
        return frame  # 완전히 화면 밖
    frame[fy0:fy1, fx0:fx1] = cv2.add(frame[fy0:fy1, fx0:fx1], sprite[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0])
    return frame


class FireEffect:
    def __init__(self, folder=FIRE_DIR):
        self.frames = load_frames(folder)

    def draw(self, frame, center, shoulder_width, elapsed):
        """elapsed초 시점의 불 한 장을 center에 어깨너비 비례 크기로 합성."""
        n = len(self.frames)
        i = min(max(int(elapsed / FIRE_DURATION_SEC * n), 0), n - 1)
        side = int(min(shoulder_width * FIRE_SCALE, 2 * max(frame.shape[:2])))  # 너무 가까이 와도 상한
        if side < 2:
            return frame
        sprite = cv2.resize(self.frames[i], (side, side), interpolation=cv2.INTER_LINEAR)
        return add_sprite(frame, sprite, *center)


def mouth_from_keypoints(xy, conf):
    """xy/conf: keypoint 17개 좌표/신뢰도. 코를 못 찾으면 None, 아니면 (코 x, 코 y, 어깨너비 또는 None)."""
    if conf[_NOSE] < _MIN_CONF:
        return None
    shoulder = None
    if conf[_LEFT_SHOULDER] >= _MIN_CONF and conf[_RIGHT_SHOULDER] >= _MIN_CONF:
        (lx, ly), (rx, ry) = xy[_LEFT_SHOULDER], xy[_RIGHT_SHOULDER]
        shoulder = ((lx - rx) ** 2 + (ly - ry) ** 2) ** 0.5
    return xy[_NOSE][0], xy[_NOSE][1], shoulder


class MouthLocator:
    """입 위치 + 어깨너비. 얼굴을 못 찾으면 마지막 위치, 그것도 없으면 화면 가운데."""

    def __init__(self, model_path=POSE_MODEL_PATH, model=None):
        """model: 이미 불러온 YOLO pose 모델이 있으면 넘겨서 같이 쓴다 (예: HandCropper의 모델)."""
        self._model = model if model is not None else YOLO(model_path)
        self._last = None
        self._shoulder = DEFAULT_SHOULDER
        self._calls = 0

    def locate(self, frame_bgr):
        self._calls += 1
        if self._last is not None and self._calls % LOCATE_EVERY != 1:
            return self._last, self._shoulder  # 사이 프레임은 직전 결과 재사용 (입은 1/10초 안에 거의 안 움직임)
        r = self._model.predict(frame_bgr, verbose=False)[0]
        kp = None
        if r.keypoints is not None and len(r.keypoints.xy) > 0:
            xy = r.keypoints.xy[0].tolist()  # hand_crop.py와 같이 가장 먼저 검출된 사람 1명
            conf = r.keypoints.conf[0].tolist() if r.keypoints.conf is not None else [1.0] * len(xy)
            kp = mouth_from_keypoints(xy, conf)
        h, w = frame_bgr.shape[:2]
        return self.update(kp, w, h)

    def update(self, kp, w, h):
        """kp: mouth_from_keypoints 결과(None 가능). 대체 규칙을 적용해 ((x, y), 어깨너비)."""
        if kp is not None:
            x, y, shoulder = kp
            if shoulder:
                self._shoulder = shoulder  # 어깨만 놓치면 직전 어깨너비 유지
            self._last = (x, y + self._shoulder * MOUTH_DROP)
        return (self._last or (w / 2, h / 2)), self._shoulder

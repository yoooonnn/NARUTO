"""PNG 시퀀스 이펙트 - effects.csv 한 줄이 이펙트 하나. 블렌더로 렌더한 effects/<folder>/*_0001.png~를 화면에 합성.

합성 방식(blend):
- add   = 화면 + 이펙트. 불/번개처럼 빛나는 것. 검정(0)은 더해도 그대로라 검은 배경 RGB PNG면 된다.
          cv2.add는 255에서 멈춘다(saturate) - numpy uint8 '+'는 255를 넘으면 0부터 다시 돌아 밝은 곳이 까매진다.
- alpha = 화면 x (1 - 알파) + 이펙트 x 알파. 연기/흙/물처럼 뒤를 가리는 것. 투명 배경 RGBA PNG가 필요하다.

위치(anchor)와 크기:
- mouth, hands = PNG 중심을 입 / 두 손목 가운데에. 한 변 = 어깨너비 x scale
- bottom       = PNG 아랫변을 화면 바닥 가운데에. 한 변 = 화면 높이 x scale (사람 위치와 무관)"""
import csv
import glob
import os
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
from ultralytics import YOLO

_DIR = os.path.dirname(__file__)
EFFECTS_CSV = os.path.join(_DIR, "effects.csv")
LOAD_SIZE = 512  # 이보다 큰 PNG는 불러올 때 줄인다 (75장 기준 RGB 59MB, 알파 118MB)
MOUTH_DROP = 0.12  # 입 y = 코 y + 어깨너비 x 이 값 ("코보다 조금 아래")
DEFAULT_SHOULDER = 250  # 어깨를 한 번도 못 잡았을 때 쓰는 어깨너비(px, 1280x720 기준)
LOCATE_EVERY = 3  # pose 모델은 N번 호출에 한 번만 (프레임당 ~20ms라 매번 돌리면 FPS가 크게 떨어짐)
POSE_MODEL_PATH = "yolov8n-pose.pt"

_NOSE, _LEFT_SHOULDER, _RIGHT_SHOULDER, _LEFT_WRIST, _RIGHT_WRIST = 0, 5, 6, 9, 10  # COCO-17 keypoint 인덱스
_MIN_CONF = 0.3


def _split_alpha(img, blend):
    """BGR(A) PNG -> (더할 BGR, 화면에 곱할 값 또는 None).
    alpha는 색에 알파를 미리 곱해 둔다(premultiplied) - 크기를 바꿔도 가장자리에 검은 테가 안 생기고 그릴 때 빠르다."""
    if blend == "add":
        return img[..., :3], None
    alpha = cv2.merge([img[..., 3]] * 3)
    return cv2.multiply(img[..., :3], alpha, scale=1 / 255), 255 - alpha


def load_frames(folder, blend, size=LOAD_SIZE):
    """folder의 PNG를 이름순으로 한 번만 읽어 [(더할 BGR, 곱할 값 또는 None)]. 폴더가 비었으면 임시 그림."""
    def load(path):
        # imread는 Windows에서 한글 경로를 못 읽어서 imdecode를 쓴다
        img = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_UNCHANGED)
        if img is None or img.ndim != 3 or (blend == "alpha" and img.shape[2] != 4):
            raise ValueError(f"{path}: {'투명 배경 RGBA' if blend == 'alpha' else '컬러'} PNG가 아닙니다")
        parts = _split_alpha(img, blend)
        if max(img.shape[:2]) <= size:
            return parts
        return tuple(p if p is None else cv2.resize(p, (size, size), interpolation=cv2.INTER_AREA) for p in parts)

    paths = sorted(glob.glob(os.path.join(folder, "*.png")))
    if not paths:
        print(f"이펙트 PNG가 없어 임시 그림을 씁니다: {folder}")
        return [_split_alpha(f, blend) for f in _placeholder_frames(size)]
    with ThreadPoolExecutor() as pool:
        return list(pool.map(load, paths))


def _placeholder_frames(size, n=30):
    """PNG가 없을 때 쓰는 임시 그림(BGRA): 주황 동심원이 커졌다가 끝에서 어두워지며 사라진다."""
    frames = []
    for i in range(n):
        t = i / (n - 1)
        r = int(size * 0.3 * min(1.0, t * 2))
        fade = 1 - max(0.0, t - 0.7) / 0.3
        img = np.zeros((size, size, 3), np.uint8)
        for rr, color in ((r, (0, 80, 255)), (r * 2 // 3, (0, 180, 255)), (r // 3, (180, 255, 255))):
            if rr > 0:
                cv2.circle(img, (size // 2, size // 2), rr, [int(c * fade) for c in color], -1)
        img = cv2.GaussianBlur(img, (0, 0), size / 40)
        frames.append(np.dstack([img, img.max(axis=2)]))
    return frames


def add_sprite(frame, sprite, keep, cx, cy):
    """sprite 중심을 (cx, cy)에 두고 frame x keep + sprite (keep=None이면 더하기만). frame을 직접 수정한다.
    화면과 겹치는 부분만 계산해서, 일부/전부가 화면 밖이어도 오류 없이 보이는 만큼만 그린다."""
    h, w = frame.shape[:2]
    sh, sw = sprite.shape[:2]
    x0, y0 = int(cx) - sw // 2, int(cy) - sh // 2  # sprite 왼쪽 위의 화면 좌표 (음수 가능)
    fx0, fy0 = max(x0, 0), max(y0, 0)
    fx1, fy1 = min(x0 + sw, w), min(y0 + sh, h)
    if fx0 >= fx1 or fy0 >= fy1:
        return frame  # 완전히 화면 밖
    part = slice(fy0 - y0, fy1 - y0), slice(fx0 - x0, fx1 - x0)
    roi = frame[fy0:fy1, fx0:fx1]
    if keep is not None:
        roi = cv2.multiply(roi, keep[part], scale=1 / 255)
    frame[fy0:fy1, fx0:fx1] = cv2.add(roi, sprite[part])
    return frame


class SpriteEffect:
    def __init__(self, folder, anchor, blend, duration_sec, scale):
        if anchor not in ("mouth", "hands", "bottom") or blend not in ("add", "alpha"):
            raise ValueError(f"effects.csv: 모르는 anchor/blend 값 ({anchor}, {blend})")
        self.anchor = anchor
        self.duration_sec = float(duration_sec)
        self.scale = float(scale)
        self.frames = load_frames(folder, blend)

    @property
    def needs_body(self):
        return self.anchor != "bottom"

    def draw(self, frame, elapsed, body=None):
        """발동 후 elapsed초 시점의 한 장을 합성. body: BodyLocator (needs_body일 때 필요)."""
        h, w = frame.shape[:2]
        n = len(self.frames)
        sprite, keep = self.frames[min(max(int(elapsed / self.duration_sec * n), 0), n - 1)]
        base = body.shoulder if self.needs_body else h
        side = int(min(base * self.scale, 2 * max(h, w)))  # 너무 가까이 와도 상한
        if side < 2:
            return frame
        cx, cy = body.position(self.anchor, w, h) if self.needs_body else (w / 2, h - side + side // 2)
        sprite = cv2.resize(sprite, (side, side), interpolation=cv2.INTER_LINEAR)
        if keep is not None:
            keep = cv2.resize(keep, (side, side), interpolation=cv2.INTER_LINEAR)
        return add_sprite(frame, sprite, keep, cx, cy)


def load_effects(path=EFFECTS_CSV):
    """effects.csv -> {이름: SpriteEffect}. PNG를 전부 읽으므로 시작할 때 한 번만 부른다."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        return {r["name"]: SpriteEffect(os.path.join(_DIR, r["folder"]), r["anchor"], r["blend"],
                                        r["duration_sec"], r["scale"]) for r in csv.DictReader(f)}


class BodyLocator:
    """입/손 위치 + 어깨너비. 못 찾으면 마지막 위치, 그것도 없으면 화면 가운데."""

    def __init__(self, model_path=POSE_MODEL_PATH, model=None):
        """model: 이미 불러온 YOLO pose 모델이 있으면 넘겨서 같이 쓴다 (예: HandCropper의 모델)."""
        self._model = model if model is not None else YOLO(model_path)
        self._last = {}  # anchor -> (x, y)
        self.shoulder = DEFAULT_SHOULDER
        self._calls = 0

    def locate(self, frame_bgr):
        """프레임마다 한 번 호출. 사이 프레임은 직전 결과를 그대로 둔다 (1/10초 안에는 거의 안 움직임)."""
        self._calls += 1
        if self._last and self._calls % LOCATE_EVERY != 1:
            return
        r = self._model.predict(frame_bgr, verbose=False)[0]
        if r.keypoints is not None and len(r.keypoints.xy) > 0:
            xy = r.keypoints.xy[0].tolist()  # hand_crop.py와 같이 가장 먼저 검출된 사람 1명
            conf = r.keypoints.conf[0].tolist() if r.keypoints.conf is not None else [1.0] * len(xy)
            self.update(xy, conf)

    def update(self, xy, conf):
        """xy/conf: keypoint 17개 좌표/신뢰도. 신뢰도가 낮은 부위는 직전 값을 유지한다."""
        def seen(*ids):
            return [xy[i] for i in ids if conf[i] >= _MIN_CONF]

        shoulders = seen(_LEFT_SHOULDER, _RIGHT_SHOULDER)
        if len(shoulders) == 2:
            (lx, ly), (rx, ry) = shoulders
            self.shoulder = ((lx - rx) ** 2 + (ly - ry) ** 2) ** 0.5 or self.shoulder
        for x, y in seen(_NOSE):
            self._last["mouth"] = (x, y + self.shoulder * MOUTH_DROP)
        wrists = seen(_LEFT_WRIST, _RIGHT_WRIST)
        if wrists:  # 한쪽만 보이면 그 손목
            self._last["hands"] = tuple(sum(v) / len(wrists) for v in zip(*wrists))

    def position(self, anchor, w, h):
        return self._last.get(anchor, (w / 2, h / 2))

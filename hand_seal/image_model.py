"""인 이미지 분류: best.pt 준비(없으면 GitHub Release에서 자동 다운로드) + 프레임 -> 인 라벨/신뢰도.
best.pt는 git에 없다(.gitignore *.pt). 다시 학습해서 올리면 새 Release를 만들고 IMAGE_MODEL_URL만 바꾼다."""
import os
import threading
import urllib.request

from ultralytics import YOLO

from hand_seal.hand_crop import HandCropper
from hand_seal.pose import hands_bbox

IMAGE_MODEL_PATH = "models/yolo/train/weights/best.pt"  # train_image.py 출력 위치와 동일
IMAGE_MODEL_URL = "https://github.com/yoooonnn/NARUTO/releases/download/model-v1/best.pt"


def ensure_image_model(path=IMAGE_MODEL_PATH, url=IMAGE_MODEL_URL):
    """path가 없으면 url에서 받아 path를 돌려준다. 이미 있으면(직접 학습한 모델 포함) 그대로 쓴다."""
    if not os.path.exists(path):
        print(f"모델 다운로드 중: {url}")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".part"  # 받다 끊겨도 깨진 best.pt가 남지 않게 다 받은 뒤 이름을 바꾼다
        urllib.request.urlretrieve(url, tmp)
        os.replace(tmp, path)
    return path


class SealRecognizer:
    """손 영역 크롭 -> best.pt 분류. 손 검출(HandPoseDetector)은 호출하는 쪽이 따로 들고 결과만 넘긴다."""

    def __init__(self):
        self._model = YOLO(ensure_image_model())
        self.cropper = HandCropper()
        self._lock = threading.Lock()  # YOLO predict는 스레드 안전 보장이 없어 직렬화 (webapp은 2인 동시 호출)

    def recognize(self, frame_bgr, hands):
        """frame_bgr: 스켈레톤/텍스트가 안 그려진 원본(collect.py와 같은 입력 분포), hands: detector.process 결과.
        (인 인덱스, 신뢰도)."""
        with self._lock:
            box = hands_bbox(hands, frame_bgr.shape[1], frame_bgr.shape[0]) or self.cropper.crop_box(frame_bgr)
            crop = frame_bgr[box[1]:box[3], box[0]:box[2]] if box else frame_bgr
            r = self._model.predict(crop, verbose=False)[0]
        return int(r.names[r.probs.top1]), float(r.probs.top1conf)

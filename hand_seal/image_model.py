"""인 이미지 분류 모델(best.pt) 경로 + 없으면 GitHub Release에서 자동 다운로드.
best.pt는 git에 없다(.gitignore *.pt). 다시 학습해서 올리면 새 Release를 만들고 IMAGE_MODEL_URL만 바꾼다."""
import os
import urllib.request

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

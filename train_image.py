import os
import shutil

from ultralytics import YOLO

IMAGE_DIR = "data/images"  # collect.py가 저장한 원본: data/images/<label>/*.jpg
YOLO_DATA_DIR = "data/images_yolo"  # 학습용으로 train/val 나눠서 재배치
VAL_EVERY = 5  # 클래스별 이미지 5장 중 1장을 검증셋으로 (5장 미만이면 전부 train)
YOLO_RUN_NAME = "train"  # exist_ok=True라 재실행해도 train2, train3... 안 쌓이고 덮어씀
# project는 반드시 절대경로여야 함 - 상대경로면 ultralytics가 지 맘대로 runs/<task>/ 밑에 또 붙여버림
YOLO_PROJECT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "yolo")


def _build_split():
    if os.path.exists(YOLO_DATA_DIR):
        shutil.rmtree(YOLO_DATA_DIR)

    for label in sorted(os.listdir(IMAGE_DIR)):
        src_dir = os.path.join(IMAGE_DIR, label)
        if not os.path.isdir(src_dir):
            continue
        images = sorted(os.listdir(src_dir))
        for i, name in enumerate(images):
            split = "val" if len(images) >= VAL_EVERY and i % VAL_EVERY == 0 else "train"
            dst_dir = os.path.join(YOLO_DATA_DIR, split, label)
            os.makedirs(dst_dir, exist_ok=True)
            os.symlink(os.path.abspath(os.path.join(src_dir, name)), os.path.join(dst_dir, name))

    return os.path.abspath(YOLO_DATA_DIR)


def main():
    assert os.path.isdir(IMAGE_DIR), f"{IMAGE_DIR}/ 에 데이터가 없습니다. 먼저 collect.py로 수집하세요."
    data_dir = _build_split()

    model = YOLO("yolov8n-cls.pt")
    model.train(
        data=data_dir, epochs=30, imgsz=224,
        project=YOLO_PROJECT, name=YOLO_RUN_NAME, exist_ok=True,
        # 좌우/상하 반전은 왼손-오른손이 바뀌어 버려 인이 깨짐 - ultralytics 기본값(fliplr=0.5)이라 명시적으로 꺼야 함
        fliplr=0.0, flipud=0.0,
        degrees=10,  # 촬영 각도 흔들림 정도의 회전 - 손 좌우 정보는 안 건드림
        # 크롭이 손 위주로 타이트해서 기본 erasing(부분 가림)이 배경 대신 손가락 자체를 가릴 확률이 높음 - 끔
        erasing=0.0,
        # 밝기(hsv_v)/채도(hsv_s)/위치·거리(translate, scale)는 기본값이 이미 충분히 적용됨
    )
    print(f"saved: {YOLO_PROJECT}/{YOLO_RUN_NAME}/weights/best.pt")


if __name__ == "__main__":
    main()

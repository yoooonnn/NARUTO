"""(1) YOLO 이미지 vs (2)(3) landmark 예측을 나란히 보여주며, 스페이스바/엔터로 수동으로
인 확정 및 술법 발동. 분신술 발동 시 화면에 분신 효과. 자동(시간 기반) 인식 버전은 demo.py."""
import time

import cv2
import joblib
from ultralytics import YOLO

from effects.clone import apply_clone
from effects.segment import YoloSegmenter
from hand_seal.hand_crop import HandCropper
from hand_seal.image_model import ensure_image_model
from hand_seal.pose import HandPoseDetector, hands_bbox, world_landmarks_to_feature
from hand_seal.seals import DISPLAY_NAMES, UNKNOWN_LABEL
from hand_seal.text import load_font, put_text_kr
from jutsu.jutsu_list import JUTSU
from jutsu.tracker import SealSequenceTracker, match

WORLD_MODEL_PATH = "models/knn.pkl"
WORLD_BOTH_MODEL_PATH = "models/knn_both.pkl"
IMAGE_MODEL_PATH = "models/yolo/train/weights/best.pt"
CAST_DISPLAY_SEC = 1.5
CLONE_JUTSU_NAME = "분신술"
CLONE_OFFSETS = (-420, 0, 420)
CLONE_DISPLAY_SEC = 4.0  # 분신 효과는 "발동" 문구보다 더 오래 유지


def _predict_world(clf, feature):
    proba = clf.predict_proba([feature])[0]
    label = int(proba.argmax())
    return f"{DISPLAY_NAMES[label]} ({proba[label]:.2f})"


def main():
    world_clf = joblib.load(WORLD_MODEL_PATH)
    world_both_clf = joblib.load(WORLD_BOTH_MODEL_PATH)
    image_clf = YOLO(ensure_image_model(IMAGE_MODEL_PATH))  # 없으면 GitHub Release에서 자동 다운로드
    clone_seg = YoloSegmenter()

    detector = HandPoseDetector()
    cropper = HandCropper()
    font = load_font()
    tracker = SealSequenceTracker()
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    cast_message, cast_until = "", 0.0
    clone_until = 0.0

    print("(1)~(3) 인 비교 + 술법 발동. 스페이스바 = (1) 기준 인 확정, 엔터 = 술법 발동, ESC = 종료.")

    try:
        while cap.isOpened():
            ok, frame = cap.read()
            if not ok:
                break
            frame = cv2.flip(frame, 1)
            clean_frame = frame.copy()  # 스켈레톤/텍스트 안 그려진 원본 - collect.py와 같은 입력 분포
            result = detector.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            detector.draw(frame, result)

            world_pred, world_both_pred = "-", "-"
            if result.hand_landmarks:
                feature = world_landmarks_to_feature(result)
                world_pred = _predict_world(world_clf, feature)
                world_both_pred = _predict_world(world_both_clf, feature)

            box = hands_bbox(result, frame.shape[1], frame.shape[0]) or cropper.crop_box(clean_frame)
            crop = clean_frame[box[1]:box[3], box[0]:box[2]] if box else clean_frame
            r = image_clf.predict(crop, verbose=False)[0]
            label = int(r.names[r.probs.top1])
            image_pred = f"{DISPLAY_NAMES[label]} ({float(r.probs.top1conf):.2f})"
            tracker.update(label if label != UNKNOWN_LABEL else None)

            # 분신술 발동 시 clone_until까지 분신 효과 합성 (세그멘테이션 비용 아끼려 필요할 때만 실행)
            if time.time() < clone_until:
                mask = clone_seg.mask(clean_frame)
                frame = apply_clone(frame, mask, CLONE_OFFSETS)

            frame = put_text_kr(frame, f"(1) 이미지: {image_pred}", (20, 20), font, (0, 255, 255))
            frame = put_text_kr(frame, f"(2) landmark-전체: {world_pred}", (20, 60), font, (255, 255, 0))
            frame = put_text_kr(frame, f"(3) landmark-양손만: {world_both_pred}", (20, 100), font, (255, 0, 255))

            seq_text = " > ".join(DISPLAY_NAMES[i].split(" ")[0] for i in tracker.sequence)
            frame = put_text_kr(frame, seq_text, (20, 140), font, (255, 255, 0))
            frame = put_text_kr(frame, "스페이스바 = (1) 기준 인 확정, 엔터 = 술법 발동", (20, 180), font, (200, 200, 200))

            if time.time() < cast_until:
                frame = put_text_kr(frame, f"발동: {cast_message}", (20, 220), font, (0, 0, 255))

            cv2.imshow("recognize_jutsu", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == 27:  # ESC
                break
            if key == ord(" "):
                tracker.confirm()
            elif key == 13:  # Enter
                jutsu_name = match(tracker.sequence, JUTSU) or "실패"
                cast_message, cast_until = jutsu_name, time.time() + CAST_DISPLAY_SEC
                if jutsu_name == CLONE_JUTSU_NAME:
                    clone_until = time.time() + CLONE_DISPLAY_SEC
                tracker.reset()
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

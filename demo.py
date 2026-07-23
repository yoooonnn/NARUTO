"""수동 확인 없이, 인을 HOLD_SEC 이상 유지하면 자동으로 시퀀스에 확정 -> 매칭되면 자동 발동.
분신술 발동 시 화면에 분신 효과."""
import time

import cv2
from ultralytics import YOLO

from effects.clone import apply_clone
from effects.segment import YoloSegmenter
from hand_seal.hand_crop import HandCropper
from hand_seal.pose import HandPoseDetector, hands_bbox
from hand_seal.seals import DISPLAY_NAMES
from hand_seal.text import load_font, put_text_kr
from jutsu.auto_confirm import AutoConfirmer
from jutsu.jutsu_list import JUTSU
from jutsu.tracker import SealSequenceTracker, match

IMAGE_MODEL_PATH = "models/yolo/train/weights/best.pt"
CONFIDENCE_THRESHOLD = 0.6  # 이 미만이면 인 확정 안 함 (Unknown과 동일 취급)
HOLD_SEC = 0.6  # 같은 인을 이 시간 이상 유지하면 자동 확정
IDLE_RESET_SEC = 3.0  # 마지막으로 인을 맺은 후 이 시간 지나면 시퀀스 자동 리셋
CAST_DISPLAY_SEC = 1.5
CLONE_JUTSU_NAME = "분신술"
CLONE_OFFSETS = (-420, 0, 420)
CLONE_DISPLAY_SEC = 4.0  # 분신 효과는 "발동" 문구보다 더 오래 유지


def main():
    image_clf = YOLO(IMAGE_MODEL_PATH)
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
    confirmer = AutoConfirmer(HOLD_SEC, CONFIDENCE_THRESHOLD)
    last_confirm_at = time.time()

    print(f"인을 {HOLD_SEC}초 이상 유지하면 자동으로 확정됩니다. "
          f"{IDLE_RESET_SEC}초 동안 새 인이 없으면 시퀀스 리셋. 'r' = 수동 리셋, ESC = 종료.")

    try:
        while cap.isOpened():
            ok, frame = cap.read()
            if not ok:
                break
            frame = cv2.flip(frame, 1)
            clean_frame = frame.copy()  # 스켈레톤/텍스트 안 그려진 원본 - collect.py와 같은 입력 분포
            result = detector.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            detector.draw(frame, result)

            box = hands_bbox(result, frame.shape[1], frame.shape[0]) or cropper.crop_box(clean_frame)
            crop = clean_frame[box[1]:box[3], box[0]:box[2]] if box else clean_frame
            r = image_clf.predict(crop, verbose=False)[0]
            raw_label = int(r.names[r.probs.top1])
            confidence = float(r.probs.top1conf)

            now = time.time()
            confirmed = confirmer.update(raw_label, confidence, now)
            if confirmed is not None:
                tracker.update(confirmed)
                tracker.confirm()
                last_confirm_at = now

                jutsu_name = match(tracker.sequence, JUTSU)
                if jutsu_name:
                    cast_message, cast_until = jutsu_name, now + CAST_DISPLAY_SEC
                    if jutsu_name == CLONE_JUTSU_NAME:
                        clone_until = now + CLONE_DISPLAY_SEC
                    tracker.reset()
                    confirmer.block_reconfirm(now)  # 같은 포즈를 계속 들고 있어도 바로 재확정되지 않게

            if tracker.sequence and now - last_confirm_at >= IDLE_RESET_SEC:
                tracker.reset()

            if now < clone_until:
                mask = clone_seg.mask(clean_frame)
                frame = apply_clone(frame, mask, CLONE_OFFSETS)

            frame = put_text_kr(frame, f"{DISPLAY_NAMES[raw_label]} ({confidence:.2f})", (20, 20), font, (0, 255, 255))
            seq_text = " > ".join(DISPLAY_NAMES[i].split(" ")[0] for i in tracker.sequence)
            frame = put_text_kr(frame, seq_text, (20, 60), font, (255, 255, 0))

            if now < cast_until:
                frame = put_text_kr(frame, f"발동: {cast_message}", (20, 100), font, (0, 0, 255))

            cv2.imshow("demo", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == 27:  # ESC
                break
            if key == ord("r"):
                tracker.reset()
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

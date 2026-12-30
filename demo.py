"""수동 확인 없이, 인을 HOLD_SEC 이상 유지하면 자동으로 시퀀스에 확정 -> 매칭되면 자동 발동.
발동한 술법의 이펙트는 jutsu_list.csv의 effect 열로 정한다 (clone = 분신, fireball = 입에서 불).

실행:  python demo.py           # 카메라로 인 인식
       python demo.py --keys    # 키보드로 인 입력 (카메라 화면은 그대로, 못 읽으면 검은 화면)

--keys 모드 인 입력: q=자 w=축 e=인 r=묘 t=진 y=사 u=오 i=미 o=신 p=유 a=술 s=해
  (분신술 = i y e, 호화구 = y i o s u e)
공통 키: Backspace = 시퀀스 리셋 (카메라 모드는 'r'도 리셋), ESC = 종료
"""
import sys
import time

import cv2
import numpy as np

from effects.clone import apply_clone
from effects.fire import FIRE_DURATION_SEC, FireEffect, MouthLocator
from effects.segment import YoloSegmenter
from hand_seal.image_model import ensure_image_model
from hand_seal.seals import DISPLAY_NAMES
from hand_seal.text import load_font, put_text_kr
from jutsu.auto_confirm import AutoConfirmer
from jutsu.jutsu_list import EFFECT, JUTSU
from jutsu.tracker import SealSequenceTracker, match

CONFIDENCE_THRESHOLD = 0.6  # 이 미만이면 인 확정 안 함 (Unknown과 동일 취급)
HOLD_SEC = 0.6  # 같은 인을 이 시간 이상 유지하면 자동 확정
IDLE_RESET_SEC = 3.0  # 마지막으로 인을 맺은 후 이 시간 지나면 시퀀스 자동 리셋
CAST_DISPLAY_SEC = 1.5
CLONE_OFFSETS = (-420, 0, 420)
CLONE_DISPLAY_SEC = 4.0  # 분신 효과는 "발동" 문구보다 더 오래 유지
# jutsu_list.csv의 effect 열 값 -> 지속 시간. 여기 없는 값(none 등)은 이펙트 없음
EFFECT_SEC = {"clone": CLONE_DISPLAY_SEC, "fireball": FIRE_DURATION_SEC}
SEAL_KEYS = "qwertyuiopas"  # battle.py와 동일 - --keys 모드: 인덱스 0~11 인 입력
KEY_TO_SEAL = {ord(c): i for i, c in enumerate(SEAL_KEYS)}
BACKSPACE_KEYS = (8, 127)  # Windows/Linux = 8, macOS의 delete 키 = 127


def main():
    keys_mode = "--keys" in sys.argv[1:]
    clone_seg = YoloSegmenter()
    fire = FireEffect()  # PNG는 여기서 한 번만 읽는다
    unknown = {e for e in EFFECT.values() if e != "none" and e not in EFFECT_SEC}
    if unknown:
        print(f"경고: jutsu_list.csv의 effect 값 {sorted(unknown)}은(는) demo.py에 없어 이펙트 없이 발동됩니다.")
    if keys_mode:
        mouth = MouthLocator()
    else:
        # 카메라 인식에만 필요한 무거운 의존성 - keys 모드는 인 분류 모델 없이 돈다
        from ultralytics import YOLO
        from hand_seal.hand_crop import HandCropper
        from hand_seal.pose import HandPoseDetector, hands_bbox
        image_clf = YOLO(ensure_image_model())  # 없으면 GitHub Release에서 자동 다운로드
        detector = HandPoseDetector()
        cropper = HandCropper()
        mouth = MouthLocator(model=cropper._model)  # 같은 yolov8n-pose를 두 번 불러오지 않게 공유
        confirmer = AutoConfirmer(HOLD_SEC, CONFIDENCE_THRESHOLD)

    font = load_font()
    tracker = SealSequenceTracker()
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    cast_message, cast_until = "", 0.0
    effect_started = {}  # effect 이름 -> 발동 시각
    last_confirm_at = time.time()
    fps, prev_t = 0.0, time.time()

    def effect_elapsed(effect, now):
        """effect가 지속 중이면 발동 후 경과 초, 아니면 None."""
        if effect not in effect_started:
            return None
        elapsed = now - effect_started[effect]
        return elapsed if elapsed < EFFECT_SEC[effect] else None

    def confirm_seal(seal, now):
        nonlocal cast_message, cast_until, last_confirm_at
        tracker.update(seal)
        tracker.confirm()
        last_confirm_at = now
        jutsu_name = match(tracker.sequence, JUTSU)
        if jutsu_name:
            cast_message, cast_until = jutsu_name, now + CAST_DISPLAY_SEC
            effect = EFFECT.get(jutsu_name, "none")
            if effect in EFFECT_SEC:
                effect_started[effect] = now
            tracker.reset()
            if not keys_mode:
                confirmer.block_reconfirm(now)  # 같은 포즈를 계속 들고 있어도 바로 재확정되지 않게

    if keys_mode:
        print("키보드로 인 입력: " + " ".join(f"{c}={DISPLAY_NAMES[i].split(' ')[0]}" for i, c in enumerate(SEAL_KEYS)))
        print("Backspace = 리셋, ESC = 종료.")
    else:
        print(f"인을 {HOLD_SEC}초 이상 유지하면 자동으로 확정됩니다. "
              f"{IDLE_RESET_SEC}초 동안 새 인이 없으면 시퀀스 리셋. 'r'/Backspace = 수동 리셋, ESC = 종료.")

    try:
        while True:
            ok, frame = cap.read() if cap is not None else (False, None)
            if not ok:
                if not keys_mode:
                    print("카메라를 읽을 수 없습니다 (다른 앱이 사용 중인지 확인).")
                    break
                if cap is not None:
                    # 매 프레임 재시도하면 MSMF 타임아웃으로 느려진다 - 한 번 실패하면 검은 화면으로 고정
                    print("카메라를 읽을 수 없어 검은 화면으로 진행합니다.")
                    cap.release()
                    cap = None
                frame = np.zeros((720, 1280, 3), dtype=np.uint8)
            else:
                frame = cv2.flip(frame, 1)
            clean_frame = frame.copy()  # 스켈레톤/텍스트 안 그려진 원본 - collect.py와 같은 입력 분포
            now = time.time()

            if keys_mode:
                status_text = "키 입력 모드"
            else:
                result = detector.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                detector.draw(frame, result)

                box = hands_bbox(result, frame.shape[1], frame.shape[0]) or cropper.crop_box(clean_frame)
                crop = clean_frame[box[1]:box[3], box[0]:box[2]] if box else clean_frame
                r = image_clf.predict(crop, verbose=False)[0]
                raw_label = int(r.names[r.probs.top1])
                confidence = float(r.probs.top1conf)
                status_text = f"{DISPLAY_NAMES[raw_label]} ({confidence:.2f})"

                confirmed = confirmer.update(raw_label, confidence, now)
                if confirmed is not None:
                    confirm_seal(confirmed, now)

            if tracker.sequence and now - last_confirm_at >= IDLE_RESET_SEC:
                tracker.reset()

            if effect_elapsed("clone", now) is not None:
                mask = clone_seg.mask(clean_frame)
                frame = apply_clone(frame, mask, CLONE_OFFSETS)

            fire_elapsed = effect_elapsed("fireball", now)
            if fire_elapsed is not None:  # pose 모델은 불이 켜진 동안만 돌린다
                center, shoulder = mouth.locate(clean_frame)
                frame = fire.draw(frame, center, shoulder, fire_elapsed)

            fps = 0.9 * fps + 0.1 / max(now - prev_t, 1e-6)  # 지수 이동평균 - 숫자가 덜 흔들림
            prev_t = now
            cv2.putText(frame, f"FPS {fps:.0f}", (frame.shape[1] - 150, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

            frame = put_text_kr(frame, status_text, (20, 20), font, (0, 255, 255))
            seq_text = " > ".join(DISPLAY_NAMES[i].split(" ")[0] for i in tracker.sequence)
            frame = put_text_kr(frame, seq_text, (20, 60), font, (255, 255, 0))

            if now < cast_until:
                frame = put_text_kr(frame, f"발동: {cast_message}", (20, 100), font, (0, 0, 255))
            if keys_mode:
                legend = "  ".join(f"{c}={DISPLAY_NAMES[i].split(' ')[0]}" for i, c in enumerate(SEAL_KEYS))
                frame = put_text_kr(frame, legend + "   Backspace=리셋", (20, frame.shape[0] - 50), font, (180, 180, 180))

            cv2.imshow("demo", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == 27:  # ESC
                break
            if key in BACKSPACE_KEYS or (key == ord("r") and not keys_mode):
                tracker.reset()
            elif keys_mode and key in KEY_TO_SEAL:
                confirm_seal(KEY_TO_SEAL[key], time.time())
    finally:
        if cap is not None:
            cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

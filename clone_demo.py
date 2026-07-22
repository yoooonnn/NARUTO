"""분신술 효과: YOLOv8n-seg로 뽑은 사람 마스크를 좌우로 복제해서 합성."""
import cv2

from effects.clone import apply_clone
from effects.segment import YoloSegmenter
from hand_seal.text import load_font, put_text_kr

OFFSETS = (-420, 0, 420)


def main():
    seg = YoloSegmenter()
    font = load_font(24)
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    print("분신술 효과 (YOLOv8n-seg). ESC = 종료.")

    try:
        while cap.isOpened():
            ok, frame = cap.read()
            if not ok:
                break
            frame = cv2.flip(frame, 1)

            mask = seg.mask(frame)
            frame = apply_clone(frame, mask, OFFSETS)
            frame = put_text_kr(frame, "분신술", (20, 20), font, (0, 255, 255))

            cv2.imshow("clone_demo", frame)
            if cv2.waitKey(1) & 0xFF == 27:
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

"""(1) YOLO 이미지 분류, (2) world landmark 전체 데이터 학습, (3) world landmark 두손만 학습
- 세 경로의 예측을 나란히 비교하는 스크립트.
train_image.py, train_knn.py, train_knn.py both를 먼저 돌려서 세 모델을 만들어둬야 함."""
import cv2
import joblib

from hand_seal.image_model import SealRecognizer
from hand_seal.pose import HandPoseDetector, world_landmarks_to_feature
from hand_seal.seals import DISPLAY_NAMES
from hand_seal.text import load_font, put_text_kr

WORLD_MODEL_PATH = "models/knn.pkl"
WORLD_BOTH_MODEL_PATH = "models/knn_both.pkl"


def predict_world(clf, feature):
    proba = clf.predict_proba([feature])[0]
    label = int(proba.argmax())
    return f"{DISPLAY_NAMES[label]} ({proba[label]:.2f})"


def main():
    world_clf = joblib.load(WORLD_MODEL_PATH)
    world_both_clf = joblib.load(WORLD_BOTH_MODEL_PATH)
    recognizer = SealRecognizer()

    detector = HandPoseDetector()
    font = load_font()
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    print("(1) YOLO 이미지 vs (2) landmark-전체 vs (3) landmark-양손만 비교. ESC = 종료.")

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
                world_pred = predict_world(world_clf, feature)
                world_both_pred = predict_world(world_both_clf, feature)

            label, confidence = recognizer.recognize(clean_frame, result)
            image_pred = f"{DISPLAY_NAMES[label]} ({confidence:.2f})"

            frame = put_text_kr(frame, f"(1) 이미지: {image_pred}", (20, 20), font, (0, 255, 255))
            frame = put_text_kr(frame, f"(2) landmark-전체: {world_pred}", (20, 60), font, (255, 255, 0))
            frame = put_text_kr(frame, f"(3) landmark-양손만: {world_both_pred}", (20, 100), font, (255, 0, 255))

            cv2.imshow("recognize", frame)
            if cv2.waitKey(1) & 0xFF == 27:
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

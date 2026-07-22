import csv
import os
import sys

import cv2

from hand_seal.pose import FEATURE_LEN, HandPoseDetector, hands_bbox, world_landmarks_to_feature
from hand_seal.seals import DISPLAY_NAMES
from hand_seal.text import load_font, put_text_kr

WORLD_DATA_DIR = "data/world"  # (2) world landmark 기반 학습용
IMAGE_DIR = "data/images"  # (1) YOLO 이미지 분류 학습용
HEADER = ["label"] + [f"f{i}" for i in range(FEATURE_LEN)]
IMAGE_MAX_SIDE = 400  # train_image.py가 어차피 224로 리사이즈해서 학습하므로 저장 단계에서 미리 축소
REF_THUMB_SIDE = 160  # 모범답안(1.jpg) 미리보기 크기


def _resize_max(img, max_side=IMAGE_MAX_SIDE):
    h, w = img.shape[:2]
    scale = max_side / max(h, w)
    if scale >= 1:
        return img
    return cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)


def _parse_label():
    if len(sys.argv) == 2 and sys.argv[1].isdigit() and 0 <= int(sys.argv[1]) < len(DISPLAY_NAMES):
        return int(sys.argv[1])
    print(f"사용법: python {os.path.basename(sys.argv[0])} <인 번호>")
    for i, name in enumerate(DISPLAY_NAMES):
        print(f"  {i}: {name}")
    sys.exit(1)


def _load_rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        reader = csv.reader(f)
        next(reader, None)  # header
        return [row for row in reader]


def _save_rows(path, rows):
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        writer.writerows(rows)


def _load_ref_thumb(image_dir):
    """label 폴더의 1.jpg를 모범답안으로 로드, 없으면 None."""
    ref_path = os.path.join(image_dir, "1.jpg")
    if not os.path.exists(ref_path):
        return None
    return _resize_max(cv2.imread(ref_path), REF_THUMB_SIDE)


def _overlay_top_right(frame, thumb, margin=10):
    h, w = thumb.shape[:2]
    frame[margin:margin + h, frame.shape[1] - margin - w:frame.shape[1] - margin] = thumb


def _detection_status(result):
    """두 손 검출 상태: "full"(둘 다 정상), "partial"(하나 이상 검출 안 됨),
    "collision"(둘 다 검출됐지만 handedness가 같아 landmarks_to_feature에서 슬롯이 겹침)."""
    handedness = [h[0].category_name for h in result.handedness]
    if len(handedness) < 2:
        return "partial"
    if len(set(handedness)) < len(handedness):
        return "collision"
    return "full"


def main():
    label = _parse_label()
    seal_name = DISPLAY_NAMES[label]

    os.makedirs(WORLD_DATA_DIR, exist_ok=True)
    world_path = os.path.join(WORLD_DATA_DIR, f"{label}.csv")
    rows = _load_rows(world_path)

    image_dir = os.path.join(IMAGE_DIR, str(label))
    os.makedirs(image_dir, exist_ok=True)
    img_count = len(os.listdir(image_dir))
    ref_thumb = _load_ref_thumb(image_dir)

    detector = HandPoseDetector()
    font = load_font()
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    print(f"'{seal_name}' 기록 중 (world: {world_path}, image: {image_dir}/). "
          f"';' = 기록, '-' = 마지막 삭제, ESC = 종료.")
    stats = {"full": 0, "partial": 0, "collision": 0}

    try:
        while cap.isOpened():
            ok, frame = cap.read()
            if not ok:
                break
            frame = cv2.flip(frame, 1)
            clean_frame = frame.copy()  # 스켈레톤/텍스트 안 그려진 원본 - 이미지 학습용
            result = detector.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            detector.draw(frame, result)
            num_hands = len(result.hand_landmarks)
            color = (0, 255, 0) if num_hands == 2 else (0, 165, 255)
            frame = put_text_kr(
                frame, f"{seal_name} (world {len(rows)} / img {img_count}) - 손 인식: {num_hands}/2",
                (20, 20), font, color)
            frame = put_text_kr(frame, "';' 기록 / '-' 삭제", (20, 55), font, color)
            if ref_thumb is not None:
                _overlay_top_right(frame, ref_thumb)

            cv2.imshow("collect", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == 27:  # ESC
                break
            if key == ord(";") and num_hands >= 1:
                feature = world_landmarks_to_feature(result)
                rows.append([label] + feature.tolist())
                _save_rows(world_path, rows)

                box = hands_bbox(result, frame.shape[1], frame.shape[0])
                image = clean_frame[box[1]:box[3], box[0]:box[2]] if box else clean_frame
                img_count += 1
                cv2.imwrite(os.path.join(image_dir, f"{img_count}.jpg"), _resize_max(image))
                if ref_thumb is None:
                    ref_thumb = _load_ref_thumb(image_dir)

                status = _detection_status(result)
                stats[status] += 1
                print(f"logged: {seal_name} (world {len(rows)}, img {img_count}, {status})")
            elif key == ord("-") and rows:
                rows.pop()
                _save_rows(world_path, rows)
                if img_count:
                    last_img = os.path.join(image_dir, f"{img_count}.jpg")
                    if os.path.exists(last_img):
                        os.remove(last_img)
                    img_count -= 1
                print(f"deleted last: {seal_name} (world {len(rows)}, img {img_count})")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        total = sum(stats.values())
        if total:
            print(f"검출 상태 집계: full={stats['full']}, partial={stats['partial']}, "
                  f"collision={stats['collision']} (총 {total}개 기록)")


if __name__ == "__main__":
    main()

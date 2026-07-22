"""Assert 기반 self-check. 실행: python -m effects.test_clone (프로젝트 루트에서)"""
import numpy as np

from effects.clone import apply_clone


def test_shifts_person_right_and_left():
    frame = np.zeros((10, 30, 3), dtype=np.uint8)
    mask = np.zeros((10, 30), dtype=np.uint8)
    mask[:, 0:5] = 255
    frame[:, 0:5] = (255, 0, 0)  # 파란 사람(BGR)

    out = apply_clone(frame, mask, offsets=(10,))
    assert (out[:, 0:5] == (255, 0, 0)).all()  # 원본 위치 유지
    assert (out[:, 10:15] == (255, 0, 0)).all()  # 오른쪽으로 10px 복제 위치
    assert (out[:, 5:10] == 0).all()  # 나머지는 배경


def test_no_mask_leaves_frame_unchanged():
    frame = np.random.randint(0, 255, (10, 30, 3), dtype=np.uint8)
    mask = np.zeros((10, 30), dtype=np.uint8)
    out = apply_clone(frame, mask, offsets=(-10, 10))
    assert (out == frame).all()


if __name__ == "__main__":
    test_shifts_person_right_and_left()
    test_no_mask_leaves_frame_unchanged()
    print("ok")

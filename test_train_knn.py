"""Assert 기반 self-check. 실행: python test_train_knn.py"""
import numpy as np

from train_knn import _both_hands_mask


def test_full_detection_kept():
    X = np.array([[1.0] * 42 + [2.0] * 42])
    assert _both_hands_mask(X).tolist() == [True]


def test_partial_detection_dropped():
    X = np.array([[1.0] * 42 + [0.0] * 42])
    assert _both_hands_mask(X).tolist() == [False]


def test_mixed_rows():
    X = np.array([
        [1.0] * 42 + [2.0] * 42,  # full
        [0.0] * 42 + [2.0] * 42,  # partial/collision (첫 슬롯 0)
        [0.0] * 84,               # 아예 없음
    ])
    assert _both_hands_mask(X).tolist() == [True, False, False]


if __name__ == "__main__":
    test_full_detection_kept()
    test_partial_detection_dropped()
    test_mixed_rows()
    print("ok")

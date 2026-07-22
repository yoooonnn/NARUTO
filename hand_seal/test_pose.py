"""Assert 기반 self-check. 실행: python -m hand_seal.test_pose (프로젝트 루트에서)"""
import numpy as np

from hand_seal.pose import hands_bbox, landmarks_to_feature, NUM_LANDMARKS, FEATURE_LEN


class _Point:
    def __init__(self, x, y):
        self.x, self.y = x, y


class _Category:
    def __init__(self, name):
        self.category_name = name


class _Result:
    def __init__(self, hands, labels):
        self.hand_landmarks = hands  # Tasks API: list[list[_Point]]
        self.handedness = [[_Category(l)] for l in labels]


def _fake_hand(offset=(0.0, 0.0), scale=1.0):
    base = np.random.RandomState(0).rand(NUM_LANDMARKS, 2)
    pts = base * scale + offset
    return [_Point(x, y) for x, y in pts]


def test_no_hands_returns_zero_vector():
    feature = landmarks_to_feature(_Result([], []))
    assert feature.shape == (FEATURE_LEN,)
    assert np.all(feature == 0)


def test_translation_invariant():
    fa = landmarks_to_feature(_Result([_fake_hand(offset=(0.0, 0.0))], ["Left"]))
    fb = landmarks_to_feature(_Result([_fake_hand(offset=(0.3, -0.2))], ["Left"]))
    assert np.allclose(fa, fb, atol=1e-6)


def test_scale_invariant():
    fa = landmarks_to_feature(_Result([_fake_hand(scale=1.0)], ["Right"]))
    fb = landmarks_to_feature(_Result([_fake_hand(scale=2.5)], ["Right"]))
    assert np.allclose(fa, fb, atol=1e-6)


def test_handedness_fixes_slot_regardless_of_crossing():
    # 왼손이 오른쪽에, 오른손이 왼쪽에 있어도(교차) 슬롯은 handedness로 고정돼야 함
    left = _fake_hand(offset=(0.8, 0.0))   # 화면상 오른쪽에 위치
    right = _fake_hand(offset=(0.1, 0.0))  # 화면상 왼쪽에 위치
    feature = landmarks_to_feature(_Result([left, right], ["Left", "Right"]))
    slot_size = NUM_LANDMARKS * 2
    assert not np.all(feature[:slot_size] == 0)  # Left 슬롯 채워짐
    assert not np.all(feature[slot_size:] == 0)  # Right 슬롯 채워짐


def test_hands_bbox_returns_none_without_hands():
    assert hands_bbox(_Result([], []), w=100, h=100) is None


def test_hands_bbox_pads_generously_around_single_hand():
    # 손 하나만 잡혀도 옆에 있을 다른 손까지 포함하도록 넉넉히 패딩돼야 함
    hand = _fake_hand(offset=(0.45, 0.45), scale=0.1)  # 프레임 중앙 근처 작은 손
    x0, y0, x1, y1 = hands_bbox(_Result([hand], ["Left"]), w=100, h=100)
    assert (x1 - x0) > 15 and (y1 - y0) > 15  # 손 자체(약 10px)보다 훨씬 넓게 패딩됨


def test_hands_bbox_clamps_to_frame():
    hand = _fake_hand(offset=(0.0, 0.0), scale=0.05)  # 프레임 모서리 근처
    x0, y0, x1, y1 = hands_bbox(_Result([hand], ["Left"]), w=100, h=100)
    assert 0 <= x0 and 0 <= y0 and x1 <= 100 and y1 <= 100


if __name__ == "__main__":
    test_no_hands_returns_zero_vector()
    test_translation_invariant()
    test_scale_invariant()
    test_handedness_fixes_slot_regardless_of_crossing()
    test_hands_bbox_returns_none_without_hands()
    test_hands_bbox_pads_generously_around_single_hand()
    test_hands_bbox_clamps_to_frame()
    print("ok")

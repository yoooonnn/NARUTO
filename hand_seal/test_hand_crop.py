"""Assert 기반 self-check. 실행: python -m hand_seal.test_hand_crop (프로젝트 루트에서)"""
from hand_seal.hand_crop import _wrist_box

_N = 17  # COCO-17: 5=L숄더, 6=R숄더, 9=L손목, 10=R손목


def _kpts(overrides):
    xy = [(0.0, 0.0)] * _N
    conf = [0.0] * _N
    for idx, (point, c) in overrides.items():
        xy[idx] = point
        conf[idx] = c
    return xy, conf


def test_no_wrists_returns_none():
    xy, conf = _kpts({})
    assert _wrist_box(xy, conf, w=640, h=480) is None


def test_single_wrist_gets_minimum_span_box():
    xy, conf = _kpts({10: ((320.0, 240.0), 0.9)})  # 오른손만 보임
    box = _wrist_box(xy, conf, w=640, h=480)
    assert box is not None
    x0, y0, x1, y1 = box
    assert x0 < 320 < x1 and y0 < 240 < y1  # 손목이 박스 안에 있음


def test_both_wrists_span_between_them():
    xy, conf = _kpts({9: ((100.0, 200.0), 0.9), 10: ((300.0, 200.0), 0.9)})
    x0, y0, x1, y1 = _wrist_box(xy, conf, w=640, h=480, pad_ratio=0.0)
    assert x0 <= 100 and x1 >= 300  # 두 손목을 다 포함


def test_clamps_to_frame():
    xy, conf = _kpts({9: ((5.0, 5.0), 0.9), 10: ((10.0, 10.0), 0.9)})
    x0, y0, x1, y1 = _wrist_box(xy, conf, w=640, h=480)
    assert x0 >= 0 and y0 >= 0


if __name__ == "__main__":
    test_no_wrists_returns_none()
    test_single_wrist_gets_minimum_span_box()
    test_both_wrists_span_between_them()
    test_clamps_to_frame()
    print("ok")

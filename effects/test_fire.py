"""Assert 기반 self-check. 실행: python -m effects.test_fire (프로젝트 루트에서)"""
from types import SimpleNamespace

import numpy as np

from effects.fire import (DEFAULT_SHOULDER, LOCATE_EVERY, MOUTH_DROP, FireEffect, MouthLocator, add_sprite,
                          mouth_from_keypoints)
from jutsu.jutsu_list import EFFECT


def test_black_sprite_adds_nothing_and_bright_saturates():
    frame = np.full((20, 20, 3), 200, np.uint8)
    sprite = np.zeros((6, 6, 3), np.uint8)
    assert (add_sprite(frame.copy(), sprite, 10, 10) == 200).all()  # 검정 = 0 -> 화면 그대로
    sprite[:] = 100
    out = add_sprite(frame.copy(), sprite, 10, 10)
    assert (out[7:13, 7:13] == 255).all()  # 200+100 -> 255에서 멈춤 (wrap 되면 44)
    assert out[0, 0, 0] == 200  # sprite 밖은 그대로


def test_offscreen_and_edges_do_not_crash():
    frame = np.zeros((20, 30, 3), np.uint8)
    sprite = np.full((10, 10, 3), 50, np.uint8)
    for cx, cy in [(-100, -100), (500, 5), (0, 0), (29, 19), (-4, 10), (15, -4)]:
        out = add_sprite(frame.copy(), sprite, cx, cy)
        assert out.shape == frame.shape
    out = add_sprite(frame.copy(), sprite, 0, 0)  # 왼쪽 위 모서리: 오른쪽 아래 1/4만 보임
    assert out[:5, :5].min() == 50 and out[5:, :].max() == 0 and out[:, 5:].max() == 0


def test_fire_draw_whole_duration_with_placeholder():
    fire = FireEffect(folder="no_such_folder")  # PNG 없음 -> 임시 불
    frame = np.zeros((72, 128, 3), np.uint8)
    for t in (-1.0, 0.0, 1.2, 2.49, 10.0):  # 범위 밖 시간도 첫/마지막 프레임으로
        fire.draw(frame.copy(), (64, 36), 60, t)
    assert fire.draw(frame.copy(), (64, 36), 60, 1.2).max() > 0  # 중간쯤엔 불이 보인다
    fire.draw(frame.copy(), (64, 36), 0, 1.2)  # 어깨너비 0이어도 오류 없음


def _kp(nose=(100, 50), nose_c=0.9, sh_c=0.9):
    xy = [(0, 0)] * 17
    conf = [0.0] * 17
    xy[0], conf[0] = nose, nose_c
    xy[5], xy[6] = (130, 90), (70, 90)  # 어깨너비 60
    conf[5] = conf[6] = sh_c
    return xy, conf


def test_mouth_position_and_fallbacks():
    loc = MouthLocator(model=object())  # 모델 없이 대체 규칙만 검사
    assert loc.update(None, 640, 360) == ((320, 180), DEFAULT_SHOULDER)  # 처음부터 못 찾음 -> 가운데

    (x, y), shoulder = loc.update(mouth_from_keypoints(*_kp()), 640, 360)
    assert shoulder == 60 and x == 100 and y == 50 + 60 * MOUTH_DROP  # 코보다 조금 아래

    assert loc.update(None, 640, 360) == ((x, y), 60)  # 놓치면 마지막 위치
    assert mouth_from_keypoints(*_kp(nose_c=0.1)) is None  # 코 신뢰도 낮음 = 못 찾음
    (_, y2), shoulder2 = loc.update(mouth_from_keypoints(*_kp(nose=(10, 10), sh_c=0.1)), 640, 360)
    assert shoulder2 == 60 and y2 == 10 + 60 * MOUTH_DROP  # 어깨만 놓치면 직전 어깨너비


class _FakePose:
    """predict 호출 횟수만 세는 가짜 모델 - 항상 코/어깨 검출."""

    def __init__(self):
        self.calls = 0

    def predict(self, frame, verbose=False):
        self.calls += 1
        xy, conf = _kp()
        kps = SimpleNamespace(xy=[SimpleNamespace(tolist=lambda: xy)], conf=[SimpleNamespace(tolist=lambda: conf)])
        return [SimpleNamespace(keypoints=kps)]


def test_locate_runs_pose_every_n_calls():
    fake = _FakePose()
    loc = MouthLocator(model=fake)
    frame = np.zeros((360, 640, 3), np.uint8)
    results = [loc.locate(frame) for _ in range(LOCATE_EVERY * 2)]
    assert fake.calls == 2  # 1번째, N+1번째만 모델 실행
    assert all(r == results[0] for r in results)  # 사이 프레임은 직전 결과 그대로
    assert results[0][0][0] == 100  # 가짜 코 x


def test_effect_column():
    assert EFFECT["분신술"] == "clone"
    assert EFFECT["화둔・호화구의 술 (우치하 일족)"] == "fireball"


if __name__ == "__main__":
    test_black_sprite_adds_nothing_and_bright_saturates()
    test_offscreen_and_edges_do_not_crash()
    test_fire_draw_whole_duration_with_placeholder()
    test_mouth_position_and_fallbacks()
    test_locate_runs_pose_every_n_calls()
    test_effect_column()
    print("ok")

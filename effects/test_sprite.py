"""Assert 기반 self-check. 실행: python -m effects.test_sprite (프로젝트 루트에서)"""
from types import SimpleNamespace

import numpy as np

from effects.sprite import (DEFAULT_SHOULDER, LOCATE_EVERY, MOUTH_DROP, BodyLocator, SpriteEffect, _split_alpha,
                            add_sprite, load_effects)
from jutsu.jutsu_list import EFFECT


def test_add_black_is_invisible_and_bright_saturates():
    frame = np.full((20, 20, 3), 200, np.uint8)
    sprite = np.zeros((6, 6, 3), np.uint8)
    assert (add_sprite(frame.copy(), sprite, None, 10, 10) == 200).all()  # 검정 = 0 -> 화면 그대로
    sprite[:] = 100
    out = add_sprite(frame.copy(), sprite, None, 10, 10)
    assert (out[7:13, 7:13] == 255).all()  # 200+100 -> 255에서 멈춤 (wrap 되면 44)
    assert out[0, 0, 0] == 200  # sprite 밖은 그대로


def test_alpha_hides_background():
    frame = np.full((20, 20, 3), 200, np.uint8)
    for alpha, expected in ((255, 40), (0, 200), (128, 120)):  # 불투명 / 투명 / 반반
        img = np.full((6, 6, 4), 40, np.uint8)
        img[..., 3] = alpha
        out = add_sprite(frame.copy(), *_split_alpha(img, "alpha"), 10, 10)
        assert abs(int(out[10, 10, 0]) - expected) <= 1, (alpha, out[10, 10])
        assert out[0, 0, 0] == 200


def test_offscreen_and_edges_do_not_crash():
    frame = np.zeros((20, 30, 3), np.uint8)
    sprite = np.full((10, 10, 3), 50, np.uint8)
    for keep in (None, sprite):
        for cx, cy in [(-100, -100), (500, 5), (0, 0), (29, 19), (-4, 10), (15, -4)]:
            assert add_sprite(frame.copy(), sprite, keep, cx, cy).shape == frame.shape
    out = add_sprite(frame.copy(), sprite, None, 0, 0)  # 왼쪽 위 모서리: 오른쪽 아래 1/4만 보임
    assert out[:5, :5].min() == 50 and out[5:, :].max() == 0 and out[:, 5:].max() == 0


def _body():
    return BodyLocator(model=object())  # 모델 없이 위치 규칙만 검사


def test_draw_whole_duration_with_placeholder():
    frame = np.zeros((72, 128, 3), np.uint8)
    for blend in ("add", "alpha"):
        fx = SpriteEffect("no_such_folder", "mouth", blend, 2.5, 0.3)  # PNG 없음 -> 임시 그림
        for t in (-1.0, 0.0, 1.2, 2.49, 10.0):  # 범위 밖 시간도 첫/마지막 프레임으로
            fx.draw(frame.copy(), t, _body())
        assert fx.draw(frame.copy(), 1.2, _body()).max() > 0  # 중간쯤엔 보인다


def test_bottom_anchor_touches_floor_without_body():
    fx = SpriteEffect("no_such_folder", "bottom", "add", 1, 0.5)
    fx.frames = [(np.full((8, 8, 3), 255, np.uint8), None)]
    for h in (71, 72):
        out = fx.draw(np.zeros((h, 128, 3), np.uint8), 0)
        ys, xs = np.nonzero(out[..., 0])
        assert ys.max() == h - 1 and ys.min() >= h // 2  # 화면 높이의 절반, 바닥에 붙음
        assert abs((xs.min() + xs.max()) / 2 - 64) <= 1


def test_wrong_csv_values_are_reported():
    for anchor, blend in (("mout", "add"), ("mouth", "ad")):
        try:
            SpriteEffect("no_such_folder", anchor, blend, 1, 1)
        except ValueError:
            continue
        raise AssertionError("오타인데 통과함")


def _kp(nose=(100, 50), nose_c=0.9, sh_c=0.9, wrist_c=(0.9, 0.9)):
    xy, conf = [(0, 0)] * 17, [0.0] * 17
    xy[0], conf[0] = nose, nose_c
    xy[5], xy[6] = (130, 90), (70, 90)  # 어깨너비 60
    conf[5] = conf[6] = sh_c
    xy[9], xy[10] = (110, 200), (90, 220)
    conf[9], conf[10] = wrist_c
    return xy, conf


def test_body_positions_and_fallbacks():
    b = _body()
    assert b.position("mouth", 640, 360) == b.position("hands", 640, 360) == (320, 180)  # 처음부터 못 찾음 -> 가운데
    assert b.shoulder == DEFAULT_SHOULDER

    b.update(*_kp())
    mouth = (100, 50 + 60 * MOUTH_DROP)  # 코보다 조금 아래
    assert b.shoulder == 60 and b.position("mouth", 640, 360) == mouth
    assert b.position("hands", 640, 360) == (100, 210)  # 두 손목 가운데

    b.update(*_kp(nose=(0, 0), nose_c=0.1, wrist_c=(0.1, 0.1)))  # 놓치면 마지막 위치
    assert b.position("mouth", 640, 360) == mouth and b.position("hands", 640, 360) == (100, 210)
    b.update(*_kp(wrist_c=(0.9, 0.1)))  # 한쪽 손목만
    assert b.position("hands", 640, 360) == (110, 200)
    b.update(*_kp(nose=(10, 10), sh_c=0.1))  # 어깨만 놓치면 직전 어깨너비
    assert b.shoulder == 60 and b.position("mouth", 640, 360) == (10, 10 + 60 * MOUTH_DROP)


def test_locate_runs_pose_every_n_calls():
    calls = []

    def predict(frame, verbose=False):
        calls.append(1)
        xy, conf = _kp()
        return [SimpleNamespace(keypoints=SimpleNamespace(
            xy=[SimpleNamespace(tolist=lambda: xy)], conf=[SimpleNamespace(tolist=lambda: conf)]))]

    b = BodyLocator(model=SimpleNamespace(predict=predict))
    for _ in range(LOCATE_EVERY * 2):
        b.locate(np.zeros((360, 640, 3), np.uint8))
        assert b.position("mouth", 640, 360)[0] == 100
    assert len(calls) == 2  # 1번째, N+1번째만 모델 실행


def test_csv_effects_load_and_match_jutsu_list():
    effects = load_effects()
    unknown = set(EFFECT.values()) - set(effects) - {"clone", "none"}
    assert not unknown, f"jutsu_list.csv의 effect가 effects.csv에 없음: {unknown}"
    assert all(len(e.frames) > 30 for e in effects.values()), "PNG가 없어 임시 그림을 쓰는 이펙트가 있음"


if __name__ == "__main__":
    test_add_black_is_invisible_and_bright_saturates()
    test_alpha_hides_background()
    test_offscreen_and_edges_do_not_crash()
    test_draw_whole_duration_with_placeholder()
    test_bottom_anchor_touches_floor_without_body()
    test_wrong_csv_values_are_reported()
    test_body_positions_and_fallbacks()
    test_locate_runs_pose_every_n_calls()
    test_csv_effects_load_and_match_jutsu_list()
    print("ok")

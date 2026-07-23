"""Assert self-check. 실행: python -m jutsu.test_auto_confirm"""
from hand_seal.seals import UNKNOWN_LABEL
from jutsu.auto_confirm import AutoConfirmer


def test_hold_confirms_once():
    ac = AutoConfirmer(hold_sec=0.6)
    assert ac.update(3, 0.9, 0.0) is None
    assert ac.update(3, 0.9, 0.3) is None
    assert ac.update(3, 0.9, 0.6) == 3
    assert ac.update(3, 0.9, 1.0) is None  # 유지 중 중복 확정 없음


def test_release_allows_reconfirm():
    ac = AutoConfirmer(hold_sec=0.6)
    ac.update(3, 0.9, 0.0)
    assert ac.update(3, 0.9, 0.6) == 3
    ac.update(UNKNOWN_LABEL, 0.9, 1.0)  # 인 풀림
    ac.update(3, 0.9, 1.2)
    assert ac.update(3, 0.9, 1.8) == 3  # 다시 들면 재확정


def test_low_confidence_ignored():
    ac = AutoConfirmer(hold_sec=0.6, conf_threshold=0.6)
    ac.update(3, 0.5, 0.0)
    assert ac.update(3, 0.5, 1.0) is None


def test_label_change_resets_hold():
    ac = AutoConfirmer(hold_sec=0.6)
    ac.update(3, 0.9, 0.0)
    ac.update(5, 0.9, 0.5)  # 다른 인으로 변경 - hold 리셋
    assert ac.update(5, 0.9, 0.9) is None
    assert ac.update(5, 0.9, 1.1) == 5


def test_block_reconfirm():
    ac = AutoConfirmer(hold_sec=0.6)
    ac.update(3, 0.9, 0.0)
    assert ac.update(3, 0.9, 0.6) == 3
    ac.block_reconfirm(0.7)
    assert ac.update(3, 0.9, 2.0) is None  # 발동 후 같은 포즈 유지해도 재확정 안 됨


if __name__ == "__main__":
    test_hold_confirms_once()
    test_release_allows_reconfirm()
    test_low_confidence_ignored()
    test_label_change_resets_hold()
    test_block_reconfirm()
    print("ok")

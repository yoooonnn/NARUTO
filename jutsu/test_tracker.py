"""Assert 기반 self-check. 실행: python -m jutsu.test_tracker (프로젝트 루트에서)"""
from jutsu.tracker import SealSequenceTracker, is_valid_prefix, match


def test_confirm_requires_button_press():
    tracker = SealSequenceTracker()
    tracker.update(2)
    assert tracker.confirm() == [2]  # 후보를 확정
    assert tracker.confirm() == [2, 2]  # 버튼 누를 때마다 확정 (중복 방지 없음)


def test_confirm_without_candidate_returns_none():
    tracker = SealSequenceTracker()
    assert tracker.confirm() is None  # 아직 인식된 인이 없음


def test_sequence_builds_across_multiple_seals():
    tracker = SealSequenceTracker()
    tracker.update(2)
    assert tracker.confirm() == [2]
    tracker.update(7)
    assert tracker.confirm() == [2, 7]
    tracker.update(8)
    assert tracker.confirm() == [2, 7, 8]


def test_reset_clears_sequence():
    tracker = SealSequenceTracker()
    tracker.update(2)
    tracker.confirm()
    tracker.reset()
    assert tracker.sequence == []


def test_match_and_prefix():
    jutsu = {(2, 7, 8): "테스트술"}
    assert match([2, 7, 8], jutsu) == "테스트술"
    assert match([2, 7], jutsu) is None
    assert is_valid_prefix([2, 7], jutsu) is True
    assert is_valid_prefix([2, 9], jutsu) is False


if __name__ == "__main__":
    test_confirm_requires_button_press()
    test_confirm_without_candidate_returns_none()
    test_sequence_builds_across_multiple_seals()
    test_reset_clears_sequence()
    test_match_and_prefix()
    print("ok")

"""Assert self-check. 실행: python -m battle.test_state"""
from battle.state import BattleState

FIREBALL = "화둔・호화구의 술 (우치하 일족)"  # damage 40
CLONE = "분신술"  # damage 15


def test_cast_and_win():
    s = BattleState(hp=100)
    assert s.apply_cast(0, CLONE) is None
    assert s.hp == [100, 85]
    s.apply_cast(0, FIREBALL)
    s.apply_cast(0, FIREBALL)
    assert s.hp[1] == 5 and s.winner is None
    assert s.apply_cast(0, FIREBALL) == 0
    assert s.hp[1] == 0


def test_finished_game_ignores_cast():
    s = BattleState(hp=10)
    s.apply_cast(0, CLONE)
    assert s.winner == 0
    s.apply_cast(1, FIREBALL)  # 끝난 뒤 반격은 무시
    assert s.hp[0] == 10 and s.winner == 0


def test_unknown_jutsu_no_damage():
    s = BattleState()
    s.apply_cast(0, "없는술법")
    assert s.hp == [100, 100]


def test_reset():
    s = BattleState(hp=10)
    s.apply_cast(0, CLONE)
    s.reset()
    assert s.hp == [10, 10] and s.winner is None


if __name__ == "__main__":
    test_cast_and_win()
    test_finished_game_ignores_cast()
    test_unknown_jutsu_no_damage()
    test_reset()
    print("ok")

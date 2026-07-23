"""배틀 코어 - 네트워크 없이 순수 상태만. 호스트가 이 로직으로 HP를 권위 계산한다."""
from jutsu.jutsu_list import DAMAGE

MAX_HP = 100


class BattleState:
    def __init__(self, hp=MAX_HP):
        self.max_hp = hp
        self.hp = [hp, hp]  # index = 플레이어 번호 (0=호스트, 1=게스트)

    def apply_cast(self, caster, jutsu_name):
        """caster(0/1)의 술법을 상대 HP에 반영. 이미 끝난 경기면 무시. 반환: winner."""
        if self.winner is None:
            target = 1 - caster
            self.hp[target] = max(0, self.hp[target] - DAMAGE.get(jutsu_name, 0))
        return self.winner

    @property
    def winner(self):
        """0/1 = 승자, None = 진행 중. cast를 순차 적용하므로 동시 0은 없음."""
        if self.hp[0] <= 0:
            return 1
        if self.hp[1] <= 0:
            return 0
        return None

    def reset(self):
        self.hp = [self.max_hp, self.max_hp]

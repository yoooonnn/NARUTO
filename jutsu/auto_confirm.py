"""demo.py 루프에 있던 시간 기반 자동 확정 로직을 분리한 상태머신. demo.py/battle.py/webapp.py 공용.
시간(now)을 인자로 받아 테스트에서 가짜 시계를 쓸 수 있다."""
from hand_seal.seals import UNKNOWN_LABEL

CONFIDENCE_THRESHOLD = 0.6  # 이 미만이면 인 확정 안 함 (Unknown과 동일 취급)
HOLD_SEC = 0.6  # 같은 인을 이 시간 이상 유지하면 자동 확정
IDLE_RESET_SEC = 3.0  # 마지막으로 인을 맺은 후 이 시간 지나면 시퀀스 자동 리셋


class AutoConfirmer:
    def __init__(self, hold_sec=HOLD_SEC, conf_threshold=CONFIDENCE_THRESHOLD):
        self.hold_sec = hold_sec
        self.conf_threshold = conf_threshold
        self._hold_label = None
        self._hold_since = 0.0
        self._confirmed_label = None  # 방금 확정한 라벨 - 같은 인 유지 중 중복 확정 방지

    def update(self, raw_label, confidence, now):
        """이번 프레임 예측 반영. 새로 확정된 인 인덱스 또는 None."""
        label = raw_label if raw_label != UNKNOWN_LABEL and confidence >= self.conf_threshold else None
        if label != self._hold_label:
            self._hold_label, self._hold_since = label, now
        if label is None:
            self._confirmed_label = None  # 인이 풀렸으니 다음에 같은 인이 와도 다시 확정 가능
            return None
        if label != self._confirmed_label and now - self._hold_since >= self.hold_sec:
            self._confirmed_label = label
            return label
        return None

    def block_reconfirm(self, now):
        """술법 발동 직후 호출: 같은 포즈를 계속 들고 있어도 바로 재확정되지 않게."""
        self._confirmed_label = self._hold_label
        self._hold_since = now

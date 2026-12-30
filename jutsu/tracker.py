class SealSequenceTracker:
    def __init__(self):
        self._sequence = []
        self._candidate = None

    def update(self, label):
        """label: 이번 프레임의 예측 인 인덱스 (인식 안 되면 None). 후보만 갱신, 자동 확정 없음."""
        self._candidate = label

    def confirm(self):
        """버튼 입력 시 호출: 현재 후보 인을 시퀀스에 확정.
        확정됐으면 현재까지의 시퀀스(list)를 반환, 후보가 없으면 None."""
        if self._candidate is None:
            return None
        self._sequence.append(self._candidate)
        return list(self._sequence)

    def reset(self):
        self._sequence = []
        self._candidate = None

    @property
    def sequence(self):
        return list(self._sequence)


def match(sequence, jutsu_dict):
    """완전히 일치하는 술법 이름, 없으면 None."""
    return jutsu_dict.get(tuple(sequence))


def is_valid_prefix(sequence, jutsu_dict):
    """sequence가 등록된 술법 중 하나라도의 앞부분과 일치하는지."""
    seq = tuple(sequence)
    return any(jutsu[:len(seq)] == seq for jutsu in jutsu_dict)


def is_imminent(sequence, jutsu_dict):
    """sequence가 어떤 술법의 '마지막 인 하나 전'까지 왔는지 (상대 술법 임박 예고용)."""
    seq = tuple(sequence)
    return bool(seq) and any(jutsu[:-1] == seq for jutsu in jutsu_dict)

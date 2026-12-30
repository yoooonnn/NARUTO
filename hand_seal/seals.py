SEAL_NAMES = [
    "子(자) Ne - 쥐(Rat)",
    "丑(축) Ushi - 소(Ox)",
    "寅(인) Tora - 호랑이(Tiger)",
    "卯(묘) U - 토끼(Hare)",
    "辰(진) Tatsu - 용(Dragon)",
    "巳(사) Mi - 뱀(Snake)",
    "午(오) Uma - 말(Horse)",
    "未(미) Hitsuji - 양(Ram)",
    "申(신) Saru - 원숭이(Monkey)",
    "酉(유) Tori - 새(Bird)",
    "戌(술) Inu - 개(Dog)",
    "亥(해) I - 돼지(Boar)",
]

# 술법 시퀀스를 이름으로 정의할 때 쓰는 인덱스 (jutsu/jutsu_list.py 등에서 사용)
SEAL_INDEX = {
    "자": 0, "축": 1, "인": 2, "묘": 3, "진": 4, "사": 5,
    "오": 6, "미": 7, "신": 8, "유": 9, "술": 10, "해": 11,
}

# 12개 인 어디에도 안 속하는 "인 아님" 클래스. SEAL_NAMES/SEAL_INDEX는 jutsu_list.py가 실제
# 술법 시퀀스 매핑에 그대로 쓰므로 손대지 않고, 표시 전용으로 하나 더 뒤에 붙임.
UNKNOWN_LABEL = len(SEAL_NAMES)
DISPLAY_NAMES = SEAL_NAMES + ["Unknown (인 아님)"]

SEAL_KEYS = "qwertyuiopas"  # 키보드 인 입력(--keys): 인덱스 0~11. web/index.html의 KEYS와 동일
KEY_TO_SEAL = {ord(c): i for i, c in enumerate(SEAL_KEYS)}


def short_name(i):
    """화면 표시용 짧은 이름. 예: 0 -> "子(자)"."""
    return DISPLAY_NAMES[i].split(" ")[0]

import csv
import os

from hand_seal.seals import SEAL_INDEX

_CSV_PATH = os.path.join(os.path.dirname(__file__), "jutsu_list.csv")


def _load(path):
    jutsu, damage = {}, {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            seals = tuple(SEAL_INDEX[s] for s in row["seals"].split("-"))
            jutsu[seals] = row["name"]
            damage[row["name"]] = int(row["damage"])
    return jutsu, damage


JUTSU, DAMAGE = _load(_CSV_PATH)

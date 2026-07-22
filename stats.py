import os

import pandas as pd

from hand_seal.seals import DISPLAY_NAMES

DATA_DIR = "data/world"
MIN_RECOMMENDED = 3  # train_knn.py의 KNeighborsClassifier(n_neighbors=3)와 맞춤


def main():
    total = 0
    for label, name in enumerate(DISPLAY_NAMES):
        path = os.path.join(DATA_DIR, f"{label}.csv")
        count = len(pd.read_csv(path)) if os.path.exists(path) else 0
        total += count
        flag = f" <- {MIN_RECOMMENDED}장 이상 권장" if count < MIN_RECOMMENDED else ""
        print(f"{label:2d}  {name:20s} {count:4d}{flag}")
    print(f"total: {total}")


if __name__ == "__main__":
    main()

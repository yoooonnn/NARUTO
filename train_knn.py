import glob
import os
import sys

import joblib
import pandas as pd
from sklearn.model_selection import cross_val_predict, cross_val_score
from sklearn.neighbors import KNeighborsClassifier

from hand_seal.pose import FEATURE_LEN
from hand_seal.seals import DISPLAY_NAMES, UNKNOWN_LABEL

DATA_DIR = "data/world"  # world landmark 기반 (collect.py의 (2) 경로)
MODEL_DIR = "models"
MODEL_PATH = os.path.join(MODEL_DIR, "knn.pkl")
MODEL_BOTH_PATH = os.path.join(MODEL_DIR, "knn_both.pkl")


def load_data(data_dir=DATA_DIR):
    paths = glob.glob(os.path.join(data_dir, "*.csv"))
    assert paths, f"{data_dir}/ 에 데이터가 없습니다. 먼저 collect.py로 수집하세요."
    df = pd.concat([pd.read_csv(p) for p in paths], ignore_index=True)
    return df.drop(columns=["label"]).values, df["label"].values


def min_class_count(y):
    return pd.Series(y).value_counts().min()


def evaluate(clf, X, y):
    """cross-val 전체/클래스별 정확도 출력. 데이터가 너무 적으면 검증 생략."""
    count = min_class_count(y)
    if count < 2:
        print("일부 인 샘플이 1개뿐이라 검증은 생략, 전체 데이터로 학습만 진행합니다.")
        return

    cv = min(3, count)
    scores = cross_val_score(clf, X, y, cv=cv)
    print(f"cross-val accuracy: {scores.mean():.3f} (cv={cv})")

    preds = cross_val_predict(clf, X, y, cv=cv)
    print("클래스별 cross-val 정확도:")
    for label in sorted(set(y)):
        mask = y == label
        acc = (preds[mask] == y[mask]).mean()
        print(f"  {DISPLAY_NAMES[label]}: {acc:.3f} ({mask.sum()}개)")


def _both_hands_mask(X):
    """한쪽 슬롯이라도 전부 0이면 그 손이 안 잡혔거나(partial) handedness가 겹쳐서
    슬롯이 덮어써진(collision) 샘플이라, 두 슬롯 다 값이 있는 행만 남김."""
    slot = FEATURE_LEN // 2
    return (X[:, :slot] != 0).any(axis=1) & (X[:, slot:] != 0).any(axis=1)


def main():
    X, y = load_data(DATA_DIR)

    # unknown은 "고정된 손모양 하나"가 아니라 온갖 다른 상태의 집합이라 KNN 최근접 이웃 매핑과
    # 안 맞음 - 여기선 아예 빼고, "인처럼 안 보이는 것"은 이미지 분류기(train_image.py) 쪽에서 담당
    known = y != UNKNOWN_LABEL
    X, y = X[known], y[known]

    model_path = MODEL_PATH
    if "both" in sys.argv:
        # 실제 인식 때도 손이 겹치면 partial/collision 벡터가 그대로 들어오는데, 학습에서
        # 그 모양을 아예 빼버리면 그 상황에 맞는 후보가 없어져 오히려 더 틀리게 됨 - 기본은 끔
        mask = _both_hands_mask(X)
        print(f"두 손 다 잡힌 샘플만 사용: {mask.sum()}/{len(mask)}")
        X, y = X[mask], y[mask]
        model_path = MODEL_BOTH_PATH

    X, y = _cap_unknown(X, y)

    # 인 개수만큼의 고정된 손모양이라 통계적 일반화보다 최근접 이웃 매핑이 적은 데이터로도 충분함
    # n_neighbors는 가장 적은 클래스의 샘플 수를 넘을 수 없어 데이터 양에 맞춰 자동으로 정함
    count = min_class_count(y)
    n_neighbors = min(5, count)
    print(f"n_neighbors={n_neighbors} (최소 클래스 샘플 수 {count}개에 맞춤)")
    clf = KNeighborsClassifier(n_neighbors=n_neighbors)
    evaluate(clf, X, y)
    clf.fit(X, y)
    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(clf, model_path)
    print(f"saved: {model_path}")


if __name__ == "__main__":
    main()

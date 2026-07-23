# goal 01 — 인 맺기 정확도 (인 잘 맺는 기능)

> 실행 금지. 사용자가 명시 지시할 때만 실행. 선행: goal 00 (자료조사), goal 00b (재미 검증 go 판정).

## 목표

12지신 인 전체를 실사용 조건(조명·배경·거리·사람 변주)에서 안정적으로 인식하게 만들고,
정확도를 숫자로 증명한다. 오인식보다 미인식이 낫다는 원칙 유지.

## 현재 상태 (전제 — 2026-07-23 코드 기준)

- 이중 모델: `models/yolo/train/weights/best.pt` (이미지 분류 — 게임 루프의 주 모델) +
  `models/knn.pkl`·`models/knn_both.pkl` (landmark KNN — 비교·보조용)
- 확정 로직의 실제 위치: `jutsu/tracker.py`는 순수 시퀀스 버퍼(update/confirm/reset)이고,
  시간·신뢰도 기반 자동 확정 상태머신(CONFIDENCE_THRESHOLD 0.6, HOLD_SEC 0.6초,
  IDLE_RESET_SEC 3.0초)은 demo.py 메인 루프에 지역 변수로 존재한다.
- match()는 완전 일치만 성공하고 demo.py는 is_valid_prefix를 쓰지 않는다 —
  오확정 1회가 나면 IDLE_RESET 3초 대기 외에 복구 수단이 없다 (step 5에서 개선).
- train_knn.py의 `_cap_unknown` 미정의 호출 버그는 2026-07-23 수정 완료(해당 줄 삭제) —
  재학습 가능 상태.
- 학습 데이터는 소량·단일 환경으로 추정. data/는 git에 없음.

## 프롬프트

```
NARUTO 저장소에서 인 인식 정확도를 게임 수준으로 끌어올려라. 순서:

1. [현황 측정] 홀드아웃 평가 스크립트 evaluate.py를 작성하라.
   - 시작 전 모델 파일 존재 검사: models/yolo/train/weights/best.pt, models/knn.pkl,
     models/knn_both.pkl. 없으면 중단하고 사용자에게 재학습(train_image.py/train_knn.py)을 요청.
   - 정답 라벨: collect.py가 저장하는 data/images/<인 번호>/ 의 디렉토리 번호가 ground truth.
   - 분리 규칙 고정: 수집 세션(수집 회차) 단위로 분리해 같은 세션의 이웃 프레임이 train과
     평가에 겹치지 않게 한다. 기존 데이터에 세션 구분이 없으면 신규 평가 세션 수집을
     사용자에게 요청하고 대기.
   - 산출: 인별 precision/recall, 12x13 혼동 행렬(Unknown 포함), 혼동 상위 3쌍.
2. [데이터 확충 계획] 혼동 행렬 기준으로 부족한 인·조건을 진단하고 collect.py 수집 가이드
   (인별 목표 장수, 조명/배경/거리/사람 변주 체크리스트)를 docs/data-collection-guide.md 로
   작성하라. 겹친 손 인(collect.py가 collision/partial로 집계하는 케이스)을 우선 보강 대상으로.
   수집 자체는 사용자가 한다.
3. [수집 후 재학습] train_image.py / train_knn.py 재학습 → evaluate.py 재실행 → 전후 비교표.
4. [게임 체감 지표] demo.py에 "시퀀스 완주율" 측정 모드를 추가하라: 지정 술법 시퀀스를
   10회 시도해 성공률·평균 소요시간 기록. 분신술(3인)·호화구(6인) 각각.
5. [오류 복구 개선] 잘못된 인이 확정되면 is_valid_prefix(jutsu/tracker.py에 이미 있음)로
   즉시 시퀀스를 조기 리셋하는 로직을 demo.py에 추가하라 — 오확정 후 3초 대기 문제 해소.
   6인 완주율 목표는 이 개선을 반영한 뒤 측정한다.
6. [튜닝] CONFIDENCE_THRESHOLD / HOLD_SEC 조정. 판정 기준: 호화구 완주율 ≥ 80% 그리고
   오발동(의도 안 한 술법 발동) ≤ 10회 시도당 1회. 트레이드오프 표 필수.

건드리지 말 것: hand_seal/ 공개 함수 시그니처, jutsu_list.csv 기존 열(name, seals)의 의미.
목표 미달 시: 혼동 상위 쌍 원인 분석 → 그래도 미달이면 "MVP 인 축소안"(사용 빈도 높은
핵심 인 6개로 시작, 나머지는 정확도 확보 후 확장)을 비교표와 함께 제안하고 중단 —
축소 결정은 사용자가 한다.
```

## 에이전트 활용

- Claude 본진: 평가 파이프라인 설계·통합.
- /codex: evaluate.py를 독립적으로 한 벌 더 구현시켜 수치 일치 교차검증
  (평가 코드 버그가 정확도 착시를 만드는 것 방지).
- Explore 서브에이전트: goal 00 보고서에서 겹친 손 문제 관련 결론 회수.
- /cursor-agent: 튜닝 과정에서 demo.py에 늘어난 실험 코드 정리 담당.

참고: 전 인 일괄 recall 0.9+는 겹친 손 인(사·진 등)에서 어려울 수 있다 —
혼동 상위 쌍 우선 개선이 기본 전략이고, 미달 시 축소안 경로가 있다.

## 완료 조건 (4요소: 산출물·검증 명령·통과 수치·증빙 로그)

- evaluate.py + 혼동 행렬 리포트 전/후 비교 (검증: `python evaluate.py`)
- docs/data-collection-guide.md (국문)
- 조기 리셋 로직 반영 + 완주율 결과표: 호화구 ≥80% & 오발동 ≤1/10 달성,
  또는 미달 원인 보고 + MVP 인 축소안

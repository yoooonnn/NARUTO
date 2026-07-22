# NARUTO

나루토 인(印) 인식 → 술법 발동 → P2P 배틀로 이어지는 프로젝트. 현재 1, 2단계(인 인식, 술법 발동) 구현됨.

## 폴더 구조

```
hand_seal/       # 재사용 핵심 로직 (MediaPipe 손 랜드마크 추출 + 정규화, 12지신 인 목록)
  pose.py         # HandPoseDetector, landmarks_to_feature
  seals.py        # SEAL_NAMES, SEAL_INDEX
  text.py         # 한글 오버레이 렌더링 (PIL)
jutsu/           # 인 시퀀스 추적 -> 술법 매칭
  tracker.py      # SealSequenceTracker (같은 인 hold_sec 유지해야 확정, reset_sec 지나면 초기화)
  jutsu_list.csv  # 술법 이름, 인 시퀀스(영문 하이픈 연결) - 여기에 술법 추가/수정
  jutsu_list.py   # jutsu_list.csv를 읽어 JUTSU: 인 시퀀스 -> 술법 이름 dict로 변환
  test_tracker.py # tracker 로직 self-check
collect.py        # 웹캠으로 학습 데이터 수집 (실행 시 인 번호 지정, ';' = 기록, '-' = 마지막 삭제)
stats.py          # 인별 수집 개수 확인
train.py          # data/*.csv 전부 모아 분류기 학습 -> model.pkl
recognize.py      # 실시간 인 인식만 (기존)
recognize_jutsu.py # 인식 + 시퀀스 추적 + 술법 발동
test_pose.py      # 랜드마크 정규화 self-check
data/<인 번호>.csv, model.pkl  # 실행 시 생성됨 (인별로 파일 분리, git에는 없음)
```

`battle/`(P2P 대전)은 해당 단계 시작할 때 추가 — 지금은 YAGNI로 생략.

## 사용법

```bash
pip install -r requirements.txt

python collect.py <인 번호>   # 예: python collect.py 0  (0=子 쥐 ... 11=亥 돼지)
                              # ';' = 한 장 기록, '-' = 마지막 기록 삭제, ESC = 종료
python stats.py       # 인별 수집 개수 확인
python train.py       # model.pkl 학습
python recognize.py         # 실시간 인식만 (ESC로 종료)
python recognize_jutsu.py   # 인식 + 인 시퀀스 추적 + 술법 발동 (ESC로 종료)
python test_pose.py             # 랜드마크 정규화 self-check
python -m jutsu.test_tracker    # 시퀀스 tracker self-check
```

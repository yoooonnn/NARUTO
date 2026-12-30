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
  jutsu_list.csv  # 술법 이름, 인 시퀀스(한글 인 이름 하이픈 연결), 데미지, effect - 여기에 술법 추가/수정
  jutsu_list.py   # jutsu_list.csv -> JUTSU(인 시퀀스 -> 이름), DAMAGE(이름 -> 데미지), EFFECT(이름 -> 이펙트)
  test_tracker.py # tracker 로직 self-check
effects/         # 술법 이펙트 (jutsu_list.csv의 effect 열 값으로 선택: clone, fireball, none)
  segment.py      # YoloSegmenter (COCO person 마스크)
  clone.py        # apply_clone (마스크 좌우 복제 합성) - effect=clone
  fire.py         # FireEffect(불 PNG 밝기 더하기 합성) + MouthLocator(YOLO pose 코/어깨 -> 입 위치) - effect=fireball
  fire/           # 블렌더로 렌더한 검은 배경 불 PNG 시퀀스 (fire_0001.png~). 없으면 임시 불로 대체
collect.py        # 웹캠으로 학습 데이터 수집 (world landmark CSV + 이미지 동시 저장, ';' = 기록, '-' = 삭제)
stats.py          # 인별 수집 개수 확인
train_knn.py      # data/world/*.csv -> models/knn.pkl, knn_both.pkl (landmark KNN)
train_image.py    # data/images/ -> YOLO 이미지 분류 (models/yolo/train/weights/best.pt)
recognize.py      # 실시간 인 인식만
recognize_jutsu.py # 3개 모델 나란히 비교 + 수동(스페이스/엔터) 술법 발동
demo.py           # 자동(HOLD_SEC 유지) 확정 + 술법 발동 + 이펙트 (--keys = 키보드로 인 입력)
data/             # 실행 시 생성됨 (git에는 없음)
```

`battle/`(P2P 대전)은 해당 단계 시작할 때 추가 — PC PoC 계획은 [PLAN.md](PLAN.md),
모바일 게임 전체 로드맵과 단계별 실행 프롬프트는 [goal/](goal/README.md).

## 사용법

### 환경 (uv, Windows / macOS 공통)

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv torch torchvision --torch-backend=auto   # 이 PC에 맞는 torch 자동 선택 (먼저!)
uv pip install --python .venv -r requirements.txt
```

- torch를 requirements.txt보다 먼저 설치해야 ultralytics가 엉뚱한 torch를 끌어오지 않는다.
  Windows + NVIDIA면 CUDA 빌드가 깔린다: `.venv\Scripts\python -c "import torch; print(torch.cuda.is_available())"` -> True.
  macOS는 GPU 가속 없이 CPU로 돈다(느리지만 동작).
- requirements.txt는 테스트를 통과한 버전으로 고정돼 있다. mediapipe 1.5.0은 Intel Mac용 빌드가 없어서 Apple Silicon Mac만 지원.
- 모델 파일은 git에 없지만 직접 복사할 필요 없다: `best.pt`는 첫 실행 때
  [GitHub Release model-v1](https://github.com/yoooonnn/NARUTO/releases/tag/model-v1)에서
  `models/yolo/train/weights/`로 자동 다운로드(`hand_seal/image_model.py`, demo/battle/webapp/recognize/recognize_jutsu 공통),
  `yolov8n-pose.pt`·`yolov8n-seg.pt`는 ultralytics가, `hand_seal/hand_landmarker.task`는 pose.py가 자동으로 받는다.
  직접 학습한 best.pt가 그 위치에 있으면 그걸 쓴다.
- 이하 `python`은 Windows `.venv\Scripts\python`, macOS `.venv/bin/python` (또는 venv 활성화 후 `python`).
- macOS는 처음 실행할 때 터미널 앱에 카메라 권한을 허용해야 한다 (시스템 설정 > 개인정보 보호 및 보안 > 카메라).

### 실행

```bash
python collect.py <인 번호>   # 예: python collect.py 0  (0=子 쥐 ... 11=亥 돼지)
                              # ';' = 한 장 기록, '-' = 마지막 기록 삭제, ESC = 종료
python stats.py       # 인별 수집 개수 확인
python train_knn.py   # landmark KNN 학습 -> models/knn.pkl, knn_both.pkl
python train_image.py # YOLO 이미지 분류 학습 -> models/yolo/train/weights/best.pt
python recognize.py         # 실시간 인식만 (ESC로 종료)
python recognize_jutsu.py   # 모델 비교 + 수동 술법 발동 (스페이스=확정, 엔터=발동, ESC=종료)
python demo.py              # 자동 확정 + 술법 발동 + 이펙트 ('r' 또는 Backspace=리셋, ESC=종료)
python demo.py --keys       # 인을 키보드로 입력 (카메라 화면은 그대로, 못 읽으면 검은 화면)
```

`--keys` 모드 키: q=자 w=축 e=인 r=묘 t=진 y=사 u=오 i=미 o=신 p=유 a=술 s=해 (battle.py와 동일),
Backspace(macOS는 delete)=리셋, ESC=종료. 분신술 = `i y e`, 호화구 = `y i o s u e`.
키가 안 먹으면 한/영 키로 영문 입력 상태인지 확인한다. 마지막 인 후 3초가 지나면 시퀀스가 자동 리셋된다.

### 이펙트 추가/조정

- 술법의 이펙트는 `jutsu/jutsu_list.csv`의 `effect` 열로 정한다 (`clone`, `fireball`, 빈 칸/`none` = 없음).
  새 이펙트는 `effects/`에 모듈을 만들고 `demo.py`의 `EFFECT_SEC`에 이름과 지속 시간을 추가한다.
- 불 위치/크기는 `effects/fire.py` 맨 위 상수로 조정: `MOUTH_DROP`(코에서 입까지, 어깨너비 비율),
  `FIRE_SCALE`(PNG 한 변 = 어깨너비 x 값), `FIRE_DURATION_SEC`(2.5초), `LOCATE_EVERY`(입 위치를 N프레임마다 갱신).
- `jutsu_list.csv`에 `demo.py`가 모르는 effect 값이 있으면 시작할 때 경고를 출력한다.
- 불 PNG는 검은 배경 RGB면 된다(알파 불필요) - 밝기를 더해 합성하므로 검정은 투명처럼 보인다.

### 테스트

```bash
python -m hand_seal.test_pose        # 랜드마크 정규화
python -m hand_seal.test_hand_crop   # 손목 기반 크롭 박스
python -m jutsu.test_tracker         # 시퀀스 tracker
python -m jutsu.test_auto_confirm    # 시간 기반 자동 확정
python -m battle.test_state          # 대전 HP/승패 상태
python -m battle.test_net            # LAN 메시지 송수신
python -m effects.test_clone         # 분신 합성
python -m effects.test_fire          # 불 합성, 화면 밖 처리, 입 위치 대체 규칙, effect 열
python -m test_train_knn             # KNN 학습 데이터 필터 (손 검출 누락 행 제거)
```

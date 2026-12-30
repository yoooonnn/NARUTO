# NARUTO

나루토 인(印) 인식 → 술법 발동 → P2P 배틀로 이어지는 프로젝트.
인 인식, 술법 발동 + 이펙트, 2인 대전(PC LAN / 웹 브라우저)까지 구현됨.

## 폴더 구조

```
hand_seal/       # 재사용 핵심 로직 (MediaPipe 손 랜드마크 추출 + 정규화, 12지신 인 목록)
  pose.py         # HandPoseDetector, landmarks_to_feature, hands_bbox
  hand_crop.py    # HandCropper (MediaPipe가 손을 놓쳤을 때 YOLO pose 손목으로 크롭)
  image_model.py  # best.pt 자동 다운로드 + SealRecognizer (프레임 -> 인 라벨/신뢰도)
  seals.py        # SEAL_NAMES, SEAL_INDEX, 키보드 입력 키(SEAL_KEYS)
  text.py         # 한글 오버레이 렌더링 (PIL)
jutsu/           # 인 시퀀스 추적 -> 술법 매칭
  tracker.py      # SealSequenceTracker (확정된 인 시퀀스 버퍼), match, is_imminent
  auto_confirm.py # AutoConfirmer (같은 인을 HOLD_SEC 유지하면 확정) + 확정/리셋 기준값
  jutsu_list.csv  # 술법 이름, 인 시퀀스(한글 인 이름 하이픈 연결), 데미지, effect - 여기에 술법 추가/수정
  jutsu_list.py   # jutsu_list.csv -> JUTSU(인 시퀀스 -> 이름), DAMAGE(이름 -> 데미지), EFFECT(이름 -> 이펙트)
effects/         # 술법 이펙트 (jutsu_list.csv의 effect 열 값으로 선택: clone, effects.csv의 이름, none)
  segment.py      # YoloSegmenter (COCO person 마스크)
  clone.py        # apply_clone (마스크 좌우 복제 합성) - effect=clone
  effects.csv     # PNG 이펙트 목록: 폴더, 위치, 합성 방식, 지속 시간, 크기 - 여기에 이펙트 추가/조정
  sprite.py       # SpriteEffect(PNG 시퀀스 합성) + BodyLocator(YOLO pose -> 입/손 위치, 어깨너비)
  fire/ chidori/ phoenix_fire/ summon_smoke/ mud_wall/ water_shark/  # 블렌더로 렌더한 PNG 시퀀스
battle/          # 대전 코어: state.py(HP/승패), net.py(TCP + JSON 한 줄)
web/index.html   # webapp.py의 브라우저 클라이언트
collect.py        # 웹캠으로 학습 데이터 수집 (world landmark CSV + 이미지 동시 저장, ';' = 기록, '-' = 삭제)
stats.py          # 인별 수집 개수 확인
train_knn.py      # data/world/*.csv -> models/knn.pkl, knn_both.pkl (landmark KNN)
train_image.py    # data/images/ -> YOLO 이미지 분류 (models/yolo/train/weights/best.pt)
recognize.py      # 모델 3개(이미지 / landmark 전체 / landmark 양손만) 예측 비교
demo.py           # 자동(HOLD_SEC 유지) 확정 + 술법 발동 + 이펙트 (--keys = 키보드로 인 입력)
battle.py         # PC 2인 LAN 대전 (host / join)
webapp.py         # 폰/PC 브라우저 대전 서버 (인식은 서버에서)
data/             # 실행 시 생성됨 (git에는 없음)
docs/             # 조사 보고서, 재미 검증 플레이테스트 기록
goal/             # 단계별 실행 프롬프트
```

PC 대전의 설계 기록은 [PLAN.md](PLAN.md)(완료), 모바일 게임 전체 로드맵과 단계별 실행 프롬프트는 [goal/](goal/README.md).
각 폴더의 `test_*.py`는 self-check ([테스트](#테스트)).

## 사용법

### 새 PC에서 처음 설치 (uv, Windows / macOS 공통)

필요한 것: git, 웹캠(없으면 `--keys` 모드), 인터넷(첫 실행 때 모델 자동 다운로드), [uv](https://docs.astral.sh/uv/getting-started/installation/).
uv 설치: Windows `winget install astral-sh.uv`, macOS `brew install uv` (설치 후 터미널을 새로 연다). Python 3.12는 uv가 받아 준다.

```bash
git clone https://github.com/yoooonnn/NARUTO.git
cd NARUTO
uv venv --python 3.12 .venv
uv pip install --python .venv torch torchvision --torch-backend=auto   # 이 PC에 맞는 torch 자동 선택 (먼저!)
uv pip install --python .venv -r requirements.txt
```

설치가 끝나면 바로 실행:

```bash
.venv\Scripts\python demo.py --keys   # Windows (macOS는 .venv/bin/python demo.py --keys)
```

숫자 `1`~`7`로 이펙트가 나오면 정상이다. `--keys`를 빼면 카메라로 인을 인식한다.

- torch를 requirements.txt보다 먼저 설치해야 ultralytics가 엉뚱한 torch를 끌어오지 않는다.
  Windows + NVIDIA면 CUDA 빌드가 깔린다: `.venv\Scripts\python -c "import torch; print(torch.cuda.is_available())"` -> True.
  macOS는 GPU 가속 없이 CPU로 돈다(느리지만 동작).
- requirements.txt는 테스트를 통과한 버전으로 고정돼 있다. mediapipe 1.5.0은 Intel Mac용 빌드가 없어서 Apple Silicon Mac만 지원.
- 모델 파일은 git에 없지만 직접 복사할 필요 없다: `best.pt`는 첫 실행 때
  [GitHub Release model-v1](https://github.com/yoooonnn/NARUTO/releases/tag/model-v1)에서
  `models/yolo/train/weights/`로 자동 다운로드(`hand_seal/image_model.py`, 모든 실행 파일 공통),
  `yolov8n-pose.pt`·`yolov8n-seg.pt`는 ultralytics가, `hand_seal/hand_landmarker.task`는 pose.py가 자동으로 받는다.
  직접 학습한 best.pt가 그 위치에 있으면 그걸 쓴다.
- 이하 `python`은 Windows `.venv\Scripts\python`, macOS `.venv/bin/python` (또는 venv 활성화 후 `python`).
- macOS는 처음 실행할 때 터미널 앱에 카메라 권한을 허용해야 한다 (시스템 설정 > 개인정보 보호 및 보안 > 카메라).

### 실행

```bash
python collect.py <인 번호>   # 예: python collect.py 0  (0=子 쥐 ... 11=亥 돼지)
                              # ';' = 한 장 기록, '-' = 마지막 기록 삭제, ESC = 종료
python stats.py       # 인별 수집 개수 확인
python train_knn.py   # landmark KNN 학습 -> models/knn.pkl ('both' 붙이면 knn_both.pkl)
python train_image.py # YOLO 이미지 분류 학습 -> models/yolo/train/weights/best.pt
python recognize.py         # 모델 3개 비교 (train_knn.py, train_knn.py both 먼저 실행 필요, ESC=종료)
python demo.py              # 자동 확정 + 술법 발동 + 이펙트 ('r' 또는 Backspace=리셋, ESC=종료)
python demo.py --keys       # 인을 키보드로 입력 (카메라 화면은 그대로, 못 읽으면 검은 화면)
python battle.py host             # LAN 대전 방 열기 (먼저 실행, --keys / --cam N 가능)
python battle.py join <호스트IP>  # 접속
python webapp.py                  # http://localhost:8000 (폰은 ngrok http 8000 주소로)
```

`--keys` 모드 키: q=자 w=축 e=인 r=묘 t=진 y=사 u=오 i=미 o=신 p=유 a=술 s=해 (battle.py와 동일),
Backspace(macOS는 delete)=리셋, ESC=종료. 분신술 = `i y e`, 호화구 = `y i o s u e`,
치도리 = `w r o`, 봉선화 = `q e a w r e`, 구치요세 = `s a p o i`, 토류벽 = `e r s a`, 수교탄 = `e w t r p t i`.
숫자 `1`~`9` = 인 없이 이펙트만 미리보기 (demo.py만, 순서는 화면 아래 안내).
키가 안 먹으면 한/영 키로 영문 입력 상태인지 확인한다. 마지막 인 후 3초가 지나면 시퀀스가 자동 리셋된다.

### 이펙트 추가/조정

1. 렌더한 PNG 시퀀스를 `effects/<폴더>/`에 넣는다 (이름순 재생, 정사각형, 512px면 충분).
2. `effects/effects.csv`에 한 줄 추가: `name,folder,anchor,blend,duration_sec,scale`
   - `blend`: `add` = 밝기 더하기(불/번개, 검은 배경 RGB) / `alpha` = 뒤를 가림(연기/흙/물, 투명 배경 RGBA)
   - `anchor`: `mouth` 입 / `hands` 두 손목 가운데 / `bottom` 화면 바닥
   - `scale`: PNG 한 변 = 어깨너비 x 값 (`bottom`은 화면 높이 x 값)
3. `jutsu/jutsu_list.csv`의 `effect` 열에 그 name을 적는다 (`clone` = 분신, 빈 칸/`none` = 없음, 모르는 값이면 시작할 때 경고).

이펙트는 `demo.py`에서만 나온다 (`battle.py`, `webapp.py`는 술법 이름과 데미지만 적용).

### 테스트

```bash
python -m hand_seal.test_pose        # 랜드마크 정규화
python -m hand_seal.test_hand_crop   # 손목 기반 크롭 박스
python -m jutsu.test_tracker         # 시퀀스 tracker
python -m jutsu.test_auto_confirm    # 시간 기반 자동 확정
python -m battle.test_state          # 대전 HP/승패 상태
python -m battle.test_net            # LAN 메시지 송수신
python -m effects.test_clone         # 분신 합성
python -m effects.test_sprite        # 합성(add/alpha), 화면 밖 처리, 위치 대체 규칙, effects.csv
python -m test_train_knn             # KNN 학습 데이터 필터 (손 검출 누락 행 제거)
```

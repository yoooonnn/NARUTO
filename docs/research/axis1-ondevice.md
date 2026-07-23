# 축 1: 모바일 온디바이스 손 인식 — 기술 조사

> 대상 프로젝트: 나루토 인(印) 인식 기반 모바일 PvP 게임
> 작성일: 2026-07-23 · 모든 링크 확인일: 2026-07-23

## 핵심 결론

- **MediaPipe HandLandmarker는 모바일 실시간 인식의 사실상 표준.** Pixel 6 기준 지연 CPU 17.12ms / GPU 12.27ms로, GPU 델리게이트 시 이론상 80fps 이상 여유가 있다. Android·iOS·Web 공통 API를 제공해 크로스플랫폼 부담이 가장 낮다. [1][2]
- **"두 손 지원"은 되지만 겹치는 포즈에서 품질이 급락한다.** HandLandmarker는 `num_hands`로 임의 개수를 잡을 수 있고 악수 같은 자기가림(self-occlusion)은 비최대억제(NMS)로 어느 정도 처리하지만, 손바닥이 부분 가려지면 BlazePalm 검출기가 통째로 실패해 landmark가 아예 안 나온다. 강한 가림에서는 재현율(recall)이 절반 수준으로 떨어진다는 로버스트니스 연구가 있다. [3][4][5]
- **iOS 단독이면 Apple Vision(VNDetectHumanHandPoseRequest)도 대안.** 21개 landmark·기본 2손 추적, iOS 14+ 내장이라 의존성 0. 단 화면 가장자리·손바닥 정면(가라테 촙)·장갑에서 약하고, 발을 손으로 오검출하는 등 한계가 명시돼 있다. 크로스플랫폼이 목표면 부적합. [6]
- **Google ML Kit에는 전용 손 인식 API가 없다.** Pose Detection(전신 33포인트)에 손·발 점이 포함될 뿐, 21포인트 손 전용 API가 아니므로 인(印) 인식용으로는 부적합. 구글 진영에서 손 인식은 MediaPipe가 정답. [7]
- **선행 나루토 인 인식 사례는 대부분 "이미지 분류(CNN 전이학습)" 접근이며 정지 이미지 90%대·라이브 80%대 정확도를 보고.** 두 손이 겹치는 인은 landmark 좌표만으로는 표현이 무너지므로, **landmark + 이미지 분류 하이브리드**가 현실적 결론이다. [8][9]

---

## 상세

### 1. MediaPipe Tasks HandLandmarker (Android·iOS) 성능·두 손 품질

**공식 벤치마크 (모델 카드, Pixel 6):** [1]
- 지연: **CPU 17.12ms / GPU 12.27ms** (HandLandmarker "full" 번들, palm detection + landmark 2모델 합산)
- 입력 해상도 192×192 또는 224×224, float16 양자화
- 학습 데이터: 실제 이미지 약 30K장 + 합성 손 모델
- 실행 모드: `IMAGE` / `VIDEO` / `LIVE_STREAM` — 비디오·라이브 모드는 이전 프레임으로 손을 추적해 느린 palm 검출을 매 프레임 돌리지 않음(추적 실패 시에만 재검출)으로 지연을 줄임 [1]

**fps 환산(추정):** GPU 12.27ms는 이론상 ~81fps에 해당하나, 카메라 파이프라인·전처리·렌더링을 합치면 실제 앱 체감은 그보다 낮다. 한 연구 구현에서는 CPU에서 121.5fps를 보고했으나 이는 손 세그멘테이션 특화 구현치로 일반화 주의. [10] (fps 환산은 **추정**)

**두 손 동시 지원:**
- `num_hands` 기본값은 문서상 **1**, 임의의 양의 정수 지정 가능. 두 손을 쓰려면 명시적으로 2 이상 설정 필요. [1]
- 구글 리서치 블로그: 손 개수를 늘려도 "multiple hands로 확장"되며, 악수 같은 두 손 자기가림 케이스도 NMS가 잘 처리한다고 서술. [4]
- 다만 개발자 후기 중 Android에서 성능 저하를 보고한 이슈도 존재(기기·빌드 설정 의존). [11]

**아키텍처(왜 이렇게 동작하나):** BlazePalm(손바닥 bounding box 검출) → landmark 회귀 → 제스처 분류의 3단계. 손바닥은 강체(rigid)라 관절 많은 손 전체보다 박스 추정이 쉽고 앵커 수를 3~5배 줄일 수 있어 선택됨. landmark 회귀 오차(손바닥 크기 정규화)는 실제+합성 혼합 학습 시 13.4%가 최적. palm detection 평균정밀도 95.7%. [4]

### 2. 대안 비교: Apple Vision / Google ML Kit

**Apple Vision — VNDetectHumanHandPoseRequest** [6]
- 21개 landmark(손가락별 4점 + 손목 1점), `maximumHandCount` 기본 **2**
- iOS 14+ / watchOS 제외 전 플랫폼, OS 내장 → 추가 의존성·모델 번들 불필요
- 성능: iPhone에서 카메라 프레임레이트로 실시간 처리 가능(정확한 fps 미명시) [6]
- 명시된 한계: ① 화면 가장자리 부분가림 손 취약 ② 카메라 정면/후면 향한 손(가라테 촙) 취약 ③ 장갑 낀 손 검출 곤란 ④ 발을 손으로 오검출하는 false positive ⑤ 신뢰도 낮은 점은 임계값(예: >0.3)으로 필터링 권장
- 판정: **iOS 전용이면 유력**하나, 안드로이드 대응 불가 → 크로스플랫폼 PvP 게임에는 부적합

**Google ML Kit** [7]
- 전용 손(hand) API **없음**. Pose Detection이 전신 33포인트(손·발 점 포함)를 주지만 21포인트 손 전용이 아니라 인(印) 인식 정밀도에 부적합
- 구글 진영에서 손 인식이 필요하면 결국 MediaPipe HandLandmarker로 귀결 [7]

**요약 비교**

| 항목 | MediaPipe HandLandmarker | Apple Vision Hand Pose | Google ML Kit |
|---|---|---|---|
| 손 전용 API | O (21점) | O (21점) | X (전신 pose에 포함) |
| 플랫폼 | Android·iOS·Web·Python | iOS/macOS (watchOS 제외) | Android·iOS |
| 두 손 | O (`num_hands`≥2 설정) | O (기본 2) | 전신 pose 기준 |
| 의존성 | 모델 번들 필요 | OS 내장 | SDK |
| 지연(공식) | CPU 17.12 / GPU 12.27ms (Pixel6) | 미명시(실시간 가능) | — |
| PvP 적합성 | **크로스플랫폼 1순위** | iOS 단독일 때만 | 인 인식엔 부적합 |

### 3. 나루토 인 인식 선행 사례

| 프로젝트 | 접근 | 모델 | 클래스 | 정확도 |
|---|---|---|---|---|
| yaxan/Naruto_Handsign_Classification [8] | 이미지 분류(전이학습) | VGG16(최고), MobileNetV2, ResNet50, InceptionV3 | 10 | 정지셋 **93.60%**, 라이브 최소 **83.33%** |
| renzobenemerito Naruto Hand Seals [9] | 이미지 분류(CNN) | MobileNetV2(정확), SqueezeNet(빠름) | 12(+unknown) | "거의 실시간·정확" 서술, 수치 미제공 |
| ben-tiki/naruto-handsign-recognition [12] | Teachable Machine + MediaPipe 손검출 | TF.js | 9 | 수치 미제공 |

**관찰:**
- 나루토 인 선행 사례는 거의 **이미지 분류(CNN 전이학습)** 노선. landmark 좌표 분류만으로 12종 인을 구분한 공개 사례는 드묾.
- yaxan 사례에서 **Dog·Serpent 클래스가 오분류 난이도 높음** — 이 인들은 두 손이 복잡하게 얽혀 손바닥/손가락 가림이 심한 포즈다. [8]
- 전이학습 팁: 네트워크의 75%까지만 동결(freeze)할 때 최적, 90~95% 동결 시 검증정확도 하락. 클래스당 증강 후 ~250장, 배경·전환용 unknown 클래스 필수. [9]
- 본 프로젝트 현황(README/PLAN)도 **YOLO 이미지 분류 + landmark KNN 병행** — 선행 사례들과 방향 일치. [내부 문서]

### 4. 두 손 겹침(occlusion)에서의 품질 저하와 알려진 해법

**문제 확인:**
- MediaPipe의 대표적 실패 모드는 **손바닥 부분가림 시 BlazePalm이 통째로 실패 → landmark 0개 산출**. [3]
- 로버스트니스(메타모픽 테스트) 연구: 강한 가림(레벨 8)에서 MediaPipe hands 재현율이 기준선 대비 **약 절반으로 하락**. [5]
- 인(印)은 본질적으로 두 손이 겹치는 포즈가 많아, landmark 순수 접근의 취약점이 정면으로 노출됨.

**알려진/권장 해법:**
1. **이미지 분류로 우회** — 겹치는 인은 landmark가 무너지므로, 손 crop 이미지를 CNN으로 직접 분류. 선행 나루토 사례들이 택한 길이며 정지 90%대 달성. [8][9]
2. **하이브리드(landmark + 이미지)** — 잘 잡히는 단순 인은 landmark(가볍고 빠름), 겹치는 어려운 인은 이미지 분류로 폴백. 본 프로젝트의 현재 YOLO+KNN 구성과 정합. [내부 문서]
3. **커스텀 학습 / 증강** — 실제+합성 혼합 학습이 landmark 오차 최소(13.4%)라는 근거. 인별 자체 촬영 데이터 + flip/rotation 증강, unknown 클래스 포함. [4][8][9]
4. **추적 보조** — Vision 진영은 `VNTrackObjectRequest`로 일시 가림·화면이탈 시 손 위치 추적 유지. MediaPipe도 비디오 모드의 프레임간 추적으로 재검출 비용을 완화. [1][6]
5. **신뢰도 임계값 필터링** — 저신뢰 landmark를 버려(예: >0.3) 겹침 구간의 노이즈 오탐 억제. [6]

---

## goal 01·02에 주는 시사점

- **goal 01 (인 인식 엔진 선택):** 크로스플랫폼(Android+iOS) PvP가 목표라면 **MediaPipe HandLandmarker를 기본 엔진으로 확정**하는 것이 합리적. iOS 전용 MVP를 먼저 낼 경우에만 Apple Vision을 고려하되, 나중에 Android 확장 시 재작업 비용을 감수해야 함. ML Kit은 후보에서 제외.
- **goal 01/02 (인식 정확도 설계):** landmark 단독으로 12종 인을 다 커버하려 하지 말 것. **두 손이 겹치는 인(예: Dog·Serpent류)은 landmark가 무너진다는 것이 선행 연구·사례로 확인**되므로, 현재의 **YOLO 이미지 분류 + landmark KNN 하이브리드 방향을 유지·강화**하는 것이 정답. 겹치는 인은 이미지 분류에 가중치.
- **goal 02 (데이터/학습 전략):** 인별 자체 촬영 + 증강(flip/rotation), 클래스당 ~250장 이상, 전환·배경용 **unknown 클래스 필수**. 전이학습 시 상위 ~25%만 학습(75% 동결)이 선행 사례의 스윗스팟. 실제+합성 혼합이 오차 최소.
- **성능 예산:** 모바일 실시간은 MediaPipe GPU 12.27ms(Pixel6) 기준 충분히 여유. 다만 인식 + 게임 렌더링 + 네트워크 이벤트(PLAN의 stdlib socket)까지 한 프레임 예산에 넣어야 하므로, **인식은 별도 스레드/추적 모드로 돌려 매 프레임 palm 재검출을 피하는 설계**를 goal 단계에서 못 박을 것.
- **리스크 플래그:** "두 손 지원 O"라는 스펙 문구를 성능 보장으로 오해하지 말 것 — 겹침 구간 재현율 반토막은 실측된 한계다. 인식 신뢰도 임계값·폴백 경로를 설계에 반드시 포함.

---

## 출처

1. Hand landmarks detection guide (모델 카드·Pixel6 지연·num_hands·모드), Google AI Edge / MediaPipe — https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker (확인 2026-07-23)
2. Hand landmarks detection guide for Android, MediaPipe — https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker/android (확인 2026-07-23)
3. On-Device, Real-Time Hand Tracking with MediaPipe (실패 모드·palm 가림), Google Research Blog — https://research.google/blog/on-device-real-time-hand-tracking-with-mediapipe/ (확인 2026-07-23)
4. 동상 — 아키텍처(BlazePalm 3단계)·NMS 두 손 처리·landmark 오차 13.4%·palm AP 95.7% (확인 2026-07-23)
5. Robustness Evaluation in Hand Pose Estimation Models using Metamorphic Testing (레벨8 가림 시 재현율 ~절반), arXiv 2303.04566 — https://arxiv.org/pdf/2303.04566 (검색 스니펫 기준, PDF 본문 직접 파싱 실패 — 수치는 검색요약 근거) (확인 2026-07-23)
6. Detect Body and Hand Pose with Vision, WWDC20 세션 10653 (21 landmark·maximumHandCount 기본2·iOS14+·한계) — https://developer.apple.com/videos/play/wwdc2020/10653/ (확인 2026-07-23)
7. Pose detection, Google ML Kit (전신 33포인트, 손 전용 API 부재) — https://developers.google.com/ml-kit/vision/pose-detection (확인 2026-07-23)
8. yaxan/Naruto_Handsign_Classification (VGG16 93.60%/라이브 83.33%, 10클래스, Dog·Serpent 난이도) — https://github.com/yaxan/Naruto_Handsign_Classification (확인 2026-07-23)
9. Naruto Hand Seals Classification (MobileNetV2/SqueezeNet, 12+unknown, 75% 동결) — https://renzobenemerito.github.io/Naruto-Hand-Seals-Classification/ (확인 2026-07-23)
10. Lightweight real-time hand segmentation leveraging MediaPipe landmark detection (CPU 121.5fps, 특화 구현), Springer — https://link.springer.com/article/10.1007/s10055-023-00858-0 (확인 2026-07-23)
11. Mediapipe has a slow performance on android (#3564), GitHub 이슈(개발자 후기) — https://github.com/google/mediapipe/issues/3564 (확인 2026-07-23)
12. ben-tiki/naruto-handsign-recognition (Teachable Machine + MediaPipe, 9제스처) — https://github.com/ben-tiki/naruto-handsign-recognition (확인 2026-07-23)
- [내부 문서] /Users/gimdongju/NARUTO/PLAN.md, README.md (현황: YOLO 이미지 분류 + landmark KNN 병행)

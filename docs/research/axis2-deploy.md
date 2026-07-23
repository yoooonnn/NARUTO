# 축 2 — 온디바이스 모델 배포 (기술 조사)

> 작성: 2026-07-23 · 대상: goal 02 (모바일 온디바이스 AI) · 성격: 웹 리서치
> 표기 규약 — 모든 사실 주장에 출처 각주 번호. 출처로 확정하지 못한 판단은 **[추정]**,
> 코드베이스 사실에 근거한 추론은 **[추론]** 으로 라벨.

---

## 핵심 결론

1. **YOLOv8-cls 변환은 3경로(TFLite / CoreML / ONNX) 전부 ultralytics `export`로 공식 지원**된다.
   `model.export(format="tflite" | "coreml" | "onnx", half=True)` 한 줄. 16개+ 포맷을 커버하며
   FP16·INT8 정밀도 옵션이 있다.[^1]
2. **분류(cls) 태스크는 검출(detect)보다 변환이 근본적으로 쉽고 안전하다.** cls 헤드는
   softmax 확률 벡터만 내보내므로 **NMS·앵커·검출 후처리가 통째로 없다.** INT8 양자화 열화
   문제가 심각하게 보고되는 곳은 전부 **검출 헤드**이며(평균 ~6.5 mAP 손실),[^2][^3] 분류는
   같은 INT8에서 열화가 훨씬 작다.[^2] → goal 02의 "FP16 우선, 열화 2%p 이내" 목표는 cls에서
   현실적이며, FP16이면 거의 무손실일 가능성이 높다 **[추론]**.
3. **경량 대안(MobileNetV3 / EfficientNet-Lite)은 필요 시의 보험**이지 1순위가 아니다.
   이미 학습된 YOLOv8-cls를 FP16으로 변환해 열화가 2%p 이내면 재학습할 이유가 없다. 열화 초과
   또는 fps 미달 시에만 MobileNetV3-Large(≈5.4M 파라미터, ImageNet top-1 75.2%)나
   EfficientNet-B0(≈5.3M, 76.3%)로 전환한다.[^4][^5]
4. **프레임워크는 Flutter 권고.** 이 프로젝트가 필요로 하는 정확한 파이프라인(YOLO cls TFLite/CoreML
   추론 + MediaPipe HandLandmarker)이 **둘 다 유지보수되는 Flutter 플러그인으로 이미 존재**한다
   (`ultralytics_yolo`, `hand_landmarker`).[^6][^7] 1인 개발자에게 단일 코드베이스 + 턴키 플러그인의
   이점이 결정적. (근거 상세는 맨 아래 "goal 02 시사점".)
5. **KNN(landmark 경로)의 모바일 대체는 sklearn 런타임 문제일 뿐 알고리즘 문제가 아니다.**
   3안 모두 실현 가능: (a) 네이티브 재구현(수백 벡터 거리계산, 의존성 0), (b) 소형 MLP 재학습 →
   TFLite(기존 TFLite 런타임 재사용), (c) sklearn-onnx → ONNX Runtime(런타임 하나 추가). goal 02가
   지목한 대로 (a)의 구현 난도가 가장 낮다.[^8][^9][^10]

---

## 상세

### 1. YOLOv8-cls의 TFLite / CoreML / ONNX 변환

**공식 지원 범위.** Ultralytics `export` 모드는 16개+ 타깃을 지원한다: TorchScript, ONNX,
OpenVINO, TensorRT, **CoreML**, TensorFlow SavedModel/GraphDef, **TFLite(LiteRT)**, Edge TPU,
NCNN, MNN, PaddlePaddle, ExecuTorch 등.[^1] 정밀도는 FP32(기본)·FP16(`half=True`)·INT8(`int8=True`)를
포맷별로 지원한다(예: Edge TPU는 INT8 전용, TorchScript FP16은 GPU 한정).[^1] 세 경로 모두 cls
가중치(`best.pt`)에 그대로 적용된다.

**cls 태스크 특성 — NMS 불필요.** 검출·세그·포즈 모델은 출력 텐서 후처리(NMS 등)가 변환의
난점이지만, 분류 모델의 출력은 클래스 확률 벡터 하나다. NMS·앵커 디코딩·박스 후처리가 존재하지
않으므로 그래프가 단순하고, 변환 시 깨질 수 있는 후처리 연산이 없다 **[추론]**. Ultralytics 문서의
NMS 관련 논의는 전부 검출 계열에 국한된다.[^1]

**알려진 함정 — 양자화 열화.**
- **INT8 full-integer 양자화는 검출에서 크게 열화**한다: 안드로이드 실측 연구에서 YOLOv8
  검출 모델이 INT8에서 평균 ~6.5 mAP(모델별 6.1–7.5) 손실.[^2] Ultralytics 이슈 트래커에도
  "Full INT8 TFLite YOLOv8s가 FP32 대비 성능을 크게 잃는다"는 보고가 있다.[^3]
- **다만 이 손실은 검출 헤드에서 발생**한다. 같은 연구가 "INT8은 검출처럼 정보량이 많은 태스크를
  단순 분류보다 훨씬 크게 해친다"고 명시.[^2] → **cls 분류기의 INT8 열화는 이보다 작다** **[추론]**.
- **동적 범위(dynamic-range) 양자화**는 대안으로 유효: 같은 연구에서 검출 mAP 손실이 최대 0.1로
  사실상 무시 가능.[^2] cls에서 FP16으로 목표 미달 시 INT8 full 대신 동적 범위를 먼저 시도할 것 **[추정]**.
- **실측 참고**: YOLOv8-nano 8-bit가 모바일에서 약 3× 속도 향상 + <1% 열화, Galaxy S24에서
  40ms/프레임 보고(단, 검출 mAP@50 0.347 기준).[^2]

**모바일 실측 성능 사례.** Ultralytics 공식 앱은 iOS=CoreML, Android=공식 Flutter 플러그인 기반
TFLite로 6개 nano 태스크 모델(검출·세그·분류·포즈·OBB 포함)을 빌드타임 번들.[^11] iOS 라이브
카메라에서 YOLO26n **검출** ≈16ms/프레임.[^11] 분류는 검출보다 가벼우므로 동급 이상 fps 기대
**[추정]**. → goal 02 단계 B의 "중급기 15fps+" 목표는 cls 기준 달성 가능성이 높다 **[추론]**.

### 2. 경량 대안 — MobileNetV3 / EfficientNet-Lite

| 모델 | 파라미터 | ImageNet top-1 | 특징 |
|---|---|---|---|
| MobileNetV3-Large | ≈5.4M | 75.2% | V2 대비 지연 20%↓, top-1 +3.2%p; SE 블록 + hard-swish[^4] |
| MobileNetV3-Small | (소형) | (낮음) | 속도 최우선; 한 벤치서 6.36ms(최속)[^5] |
| EfficientNet-B0 | ≈5.3M | 76.3% | 정확도/지연 균형 최상; 한 벤치서 ≈17ms[^5] |
| EfficientNet-Lite | (변형) | — | 모바일·양자화 친화(SE 제거·swish→relu6) **[추정, 일반지식]** |

- 라즈베리파이5 TFLite 참고치: MobileNetV3-Small ≈200fps, Large ≈80fps.[^12] (모바일 SoC는
  다르지만 상대적 경량성의 방증.)
- **트레이드오프 요지**: MobileNetV3-Small = 속도 최우선/정확도 양보, EfficientNet-B0 = 정확도
  최상/지연 여전히 실사용권. 12지신 12클래스 커스텀 분류기라면 셋 다 전이학습으로 쉽게 붙고
  TFLite 네이티브다 **[추론]**.
- **의사결정 규칙 [추론]**: 기존 YOLOv8-cls FP16 변환이 열화 2%p 이내 + 15fps+ 를 만족하면
  경량 재학습 불필요. 미달 시에만 (정확도 부족 → EfficientNet-B0 / fps 부족 → MobileNetV3-Small)
  방향으로 재학습. 이는 goal 02가 "MobileNet 계열 재학습(사용자 승인 후)"을 최후수단으로 둔 것과 일치.

### 3. 앱 프레임워크 비교 — 카메라 스트림 + ML 추론 관점

**Flutter**
- **결정적 강점: 이 파이프라인 전용 플러그인이 이미 존재.**
  - `ultralytics_yolo`(공식): Android TFLite + iOS CoreML로 YOLO 태스크(분류 포함) 실행.[^6][^11]
  - `hand_landmarker`(pub.dev): MediaPipe HandLandmarker를 JNI로 브리지, **모델 번들 내장**,
    LIVE_STREAM 모드로 전용 백그라운드 스레드에서 추론, raw YUV plane을 네이티브로 직접 전달해
    직렬화 오버헤드 회피.[^7]
  - `tflite_flutter`(GPU delegate), `google_ml_kit` 등 생태계 성숙.[^13]
- **알려진 병목**: 플랫폼 채널 왕복이 추론 호출당 ≈5ms 추가 — 연속 스트리밍에서 누적되면 체감.[^13]
  단, 위 플러그인들은 추론을 네이티브 측에서 끝내고 결과만 넘겨 이 병목을 우회. 고빈도 UI(HP바/
  시퀀스 갱신) 상태 업데이트의 프레임 안정성은 Flutter가 유리하다는 평가.[^13][^14]

**React Native**
- `react-native-fast-tflite`(mrousavy): **JSI 기반**으로 near-native 속도, Android(GPU delegate;
  NNAPI는 Android 15에서 deprecated)·iOS(CoreML/Metal) 가속 지원, VisionCamera 프레임 프로세서 +
  `vision-camera-resize-plugin`과 결합.[^15][^16] 활발히 유지보수되나 "as is / 여가 시간 개발" 명시.[^15]
  (주: 일부 오래된 글은 "안드로이드 미동작"을 언급하나[^16] 현재 README는 Android 가속을 명시 —
  과거 링킹 이슈로 판단 **[추정]**.)
- **병목**: MediaPipe 손 검출은 **턴키 플러그인이 없어** iOS(Swift)·Android(Kotlin) 네이티브
  프레임 프로세서를 직접 작성해야 한다.[^17] goal 02 단계 B(MediaPipe Tasks 통합)에서 RN은 Flutter보다
  손이 많이 간다 **[추론]**.

**네이티브(Kotlin/Swift)**
- MediaPipe Tasks·TFLite·CoreML 모두 1급 지원, 브리지 오버헤드 0, 제어권 최대. 성능 상한이 가장 높다.
- **비용**: 코드베이스 2벌. 1인 개발자에겐 동일 기능을 두 번 만드는 부담이 가장 크다 **[추론]**.

**1인 개발자 요약 [추론]**: Flutter가 "필요한 두 ML 조각이 이미 플러그인화 + 단일 코드베이스"라는
두 축에서 앞선다. RN은 TFLite는 좋으나 MediaPipe 네이티브 글루가 부담. 네이티브는 성능 상한이
높지만 2배 작업량. 이 프로젝트는 극한 성능(cls는 이미 가벼움)보다 **개발 속도·이식 리스크 최소화**가
관건이므로 Flutter가 부합.

### 4. sklearn KNN의 모바일 대체 경로

문제의 본질(goal 02 명시): **KNN 알고리즘이 아니라 sklearn 런타임이 모바일에 없다.** sklearn +
의존성은 로드 전 최소 ~200MB 메모리를 요구해 모바일 부적합.[^8]

| 안 | 방법 | 정확도 | 지연 | 메모리/의존성 | 비고 |
|---|---|---|---|---|---|
| (a) 네이티브 재구현 | 저장 벡터 수백 개 거리계산을 Dart/Kotlin/Swift로 | KNN과 **동일**(수치 재현) **[추론]** | 수백 벡터면 무시 가능 **[추정]** | **의존성 0** | 구현 사소, goal 02 권장 |
| (b) 소형 MLP → TFLite | 기존 학습셋으로 tiny Keras MLP 학습 후 `from_keras_model` 변환[^9] | KNN 근사(재학습 품질에 의존) **[추정]** | TFLite 추론(빠름) | **기존 TFLite 런타임 재사용** | 런타임 통일에 유리 |
| (c) sklearn-onnx → ONNX RT | `skl2onnx.convert_sklearn`로 KNN → ONNX, ONNX Runtime Mobile(NNAPI/CoreML)[^8][^10] | KNN과 동일(변환 정확) | ONNX RT 추론 | **런타임 1개 추가** | KNN 공식 지원[^10] |

- **(a)** 이 앱은 landmark 벡터가 소수(저장 벡터 수백 개)라 브루트포스 거리계산이 즉각적이다.
  외부 의존성이 전혀 늘지 않아 1인 유지보수에 가장 안전 **[추론]**.
- **(b)** MediaPipe/YOLO가 이미 TFLite 런타임을 쓰므로 MLP도 TFLite로 통일하면 런타임이 하나로
  수렴. sklearn MLPClassifier ↔ Keras 재구현은 사실상 drop-in 가능.[^9]
- **(c)** sklearn-onnx는 대부분의 sklearn 모델(KNN 포함)을 변환하며 ONNX Runtime은 iOS CoreML·
  Android NNAPI 다중 타깃 지원.[^8][^10] 다만 TFLite/MediaPipe 위에 ONNX RT를 또 얹어 런타임이
  2개가 되는 게 단점 **[추론]**.

---

## goal 02에 주는 시사점

### 프레임워크 추천: **Flutter** (근거 필수)

1. **이 프로젝트의 두 ML 조각이 모두 유지보수 플러그인으로 존재.** `ultralytics_yolo`가 YOLO cls의
   TFLite(Android)/CoreML(iOS) 배포를 담당하고,[^6][^11] `hand_landmarker`가 MediaPipe HandLandmarker를
   모델 번들·JNI 최적화·LIVE_STREAM으로 감싼다.[^7] 이는 goal 02 **단계 A(모델 변환)**·**단계 B
   (MediaPipe Tasks + 모델 추론 파이프라인)**의 위험을 직접 낮춘다.
2. **단일 코드베이스 = 1인 개발자 적합.** 네이티브(코드 2벌) 대비 작업량 절반. RN은 TFLite는 좋으나
   MediaPipe 손 검출을 네이티브로 직접 붙여야 해[^17] 이식 리스크가 크다.
3. **cls는 이미 가벼워 성능 상한이 병목이 아니다.** iOS 라이브 검출 ≈16ms[^11] 기준, 더 가벼운
   분류로 15fps+/200ms 목표는 여유 **[추론]**. 네이티브의 성능 상한 이점이 이 앱에선 결정적이지 않다.
4. **KNN 대체가 프레임워크와 무관하게 쉽다.** 4절 (a) 네이티브 재구현(Dart)이면 의존성 0, 또는
   (b) tiny MLP → TFLite로 런타임 통일. 둘 다 Flutter에서 자연스럽다.

### 검증 필요 항목 (권고 채택 시 goal 02 착수 초반에 확인) **[추정]**

- `ultralytics_yolo` 플러그인이 **커스텀 학습 12클래스 `best.pt` 변환본**을 로드하고, 상태머신이
  필요로 하는 **원시 클래스 확률 벡터**를 노출하는지 확인. 미지원 시 `tflite_flutter`로 직접 추론하는
  경로로 폴백(변환은 ultralytics `export`로 동일 수행). — **[추정, 문서·실측 검증 요]**
- goal 02 단계 A-3의 **crop fallback(YOLOv8n-pose)** 도 동일 `export` 경로로 TFLite 변환 가능하나,
  플러그인이 pose 태스크를 노출하는지 별도 확인 필요. 미지원 시 전체 프레임 분류 대체안과 정확도 비교.
- goal 02 단계 B-5의 **미러/handedness 정합**은 프레임워크 무관 리스크 — Flutter 전면 카메라의
  미러·handedness 규약이 데스크톱(cv2.flip 후 라벨 되뒤집기) 규약과 일치하는지 골든 케이스로 검증.

### 양자화 전략 요약 (단계 A 게이트) **[추론]**

FP16 우선(cls는 거의 무손실 예상[^2]) → 열화 2%p 초과 시 **INT8 full 대신 동적 범위 양자화 먼저**
시도[^2] → 그래도 미달 시 EfficientNet-B0/MobileNetV3 재학습(사용자 승인). 검출 계열의 심한 INT8
열화 사례[^2][^3]는 cls에 그대로 적용되지 않으므로 과도한 비관 금지.

---

## 출처

모든 링크 확인 날짜: **2026-07-23**.

[^1]: Ultralytics Docs — Export 모드(지원 포맷 16개+, FP16/INT8, 포맷별 제약). https://docs.ultralytics.com/modes/export/
[^2]: "Hardware optimization on Android for inference of AI models" (arXiv 2511.13453) — INT8 검출 평균 ~6.5 mAP 손실, 동적범위 최대 0.1 손실, INT8이 검출>분류를 더 해침, Galaxy S24 40ms 사례. https://arxiv.org/pdf/2511.13453
[^3]: Ultralytics GitHub Issue #9473 — Full INT8 TFLite YOLOv8s가 FP32 대비 성능 크게 저하. https://github.com/ultralytics/ultralytics/issues/9473
[^4]: "Searching for MobileNetV3" (Howard et al., ICCV 2019; arXiv 1905.02244) — MobileNetV3-Large top-1 75.2%, V2 대비 지연 20%↓·정확도 +3.2%p, SE+hard-swish. https://arxiv.org/pdf/1905.02244
[^5]: "Deep Learning-Based Meat Freshness Detection…" (arXiv) — MobileNetV3-Small 6.36ms(최속), EfficientNet-B0 76.3% top-1·≈17ms, 파라미터 비교. https://arxiv.org/pdf/2603.00368
[^6]: `ultralytics_yolo` Flutter 플러그인(pub.dev) — Android TFLite + iOS CoreML로 YOLO 태스크 실행. https://pub.dev/packages/ultralytics_yolo
[^7]: `hand_landmarker` Flutter 플러그인(pub.dev) — MediaPipe HandLandmarker, 모델 번들 내장, JNI 브리지, LIVE_STREAM/백그라운드 스레드, raw YUV 직접 전달. https://pub.dev/packages/hand_landmarker
[^8]: Microsoft Open Source Blog — "Accelerate and simplify Scikit-learn model inference with ONNX Runtime"(sklearn ~200MB 오버헤드, ONNX RT 모바일/임베디드 대안, iOS CoreML·Android NNAPI). https://opensource.microsoft.com/blog/2020/12/17/accelerate-simplify-scikit-learn-model-inference-onnx-runtime/
[^9]: SciKeras 문서 — Keras MLP를 sklearn MLPClassifier의 drop-in으로 구현 / Keras→TFLite 변환(`tf.lite.TFLiteConverter.from_keras_model`). https://adriangb.com/scikeras/stable/notebooks/MLPClassifier_MLPRegressor.html
[^10]: sklearn-onnx(skl2onnx) — 지원 모델 목록에 KNN 포함, `convert_sklearn`으로 ONNX 변환. https://onnx.ai/sklearn-onnx/supported.html
[^11]: Ultralytics YOLO iOS App (GitHub) / Google Play Android 앱 — iOS CoreML·Android(공식 Flutter 플러그인) TFLite, 6개 nano 태스크(분류 포함) 번들, iOS 라이브 검출 ≈16ms/프레임. https://github.com/ultralytics/yolo-ios-app · https://play.google.com/store/apps/details?id=com.ultralytics.yolo
[^12]: Zbotic — "Image Classification on Edge Device: MobileNet and Pi 5"(라즈베리파이5 TFLite: MobileNetV3-Small ≈200fps, Large ≈80fps). https://zbotic.in/image-classification-on-edge-device-mobilenet-and-pi-5/
[^13]: AppMatic Tech / Sidetool — Flutter vs RN AI 앱 비교(tflite_flutter GPU delegate, 플랫폼 채널 ≈5ms/호출 오버헤드, google_ml_kit). https://appmatictech.com/insights/flutter-vs-react-native-ai-apps/ · https://www.sidetool.co/post/flutter-vs-react-native-2025-ai-development-showdown/
[^14]: SynergyBoat — "Flutter vs React Native vs Native: 2025 Performance Benchmark"(프레임 안정성·자원 예측성). https://www.synergyboat.com/blog/flutter-vs-react-native-vs-native-performance-benchmark-2025
[^15]: `react-native-fast-tflite` README(mrousavy) — JSI, Android GPU delegate(NNAPI Android15 deprecated)·iOS CoreML/Metal, VisionCamera 프레임 프로세서 통합, "as is/여가 개발". https://github.com/mrousavy/react-native-fast-tflite/blob/main/README.md
[^16]: VisionCamera Frame Processors 문서 — 프레임 프로세서 + resize 플러그인으로 모델 입력 변환. https://react-native-vision-camera.com/docs/guides/frame-processors-tips
[^17]: Medium(John Nguyen) — "Integrating MediaPipe Hand Detection in React Native"(iOS Swift·Android 네이티브 프레임 프로세서 직접 구현 필요). https://medium.com/@dev-john-nguyen/integrating-mediapipe-hand-detection-in-react-native-f57c46aaab3a

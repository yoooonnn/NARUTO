# goal 00 — 자료 조사

> 실행 금지. 사용자가 명시 지시할 때만 아래 프롬프트를 실행한다.

## 목표

나루토 인(印) 인식 기반 모바일 PvP 게임을 만들기 위해 필요한 기술·시장·법적 사실을
조사하고, 이후 goal들의 설계 결정에 바로 쓸 수 있는 보고서를 만든다.

## 프롬프트

```
/deep-research 를 사용해 다음 4개 축을 조사하고, 결과를 국문 보고서로 저장하라.
파일명 고정: docs/research/axis1-ondevice.md, axis2-deploy.md, axis3-network.md,
axis4-market-legal.md, summary.md. 조사만 하고 코드는 수정하지 않는다.

[축 1 — 모바일 온디바이스 손 인식]
- MediaPipe Hands / MediaPipe Tasks (Android·iOS)의 실기기 성능(fps, 지연), 두 손 지원 품질
- 대안: Apple Vision framework (VNDetectHumanHandPoseRequest), ML Kit
- 나루토 인 인식 선행 사례 (GitHub, 논문, 블로그 — "naruto hand seal recognition" 등)
- 12지신 인처럼 두 손이 겹치는 포즈에서 landmark 품질이 떨어지는 문제의 알려진 해법
  (이미지 분류로 우회, 커스텀 학습 등)

[축 2 — 온디바이스 모델 배포]
- YOLOv8-cls → TFLite / CoreML / ONNX 변환 경로와 모바일 실측 성능
- 경량 대안: MobileNetV3, EfficientNet-Lite 이미지 분류
- 앱 프레임워크 비교: Flutter vs React Native vs 네이티브 (카메라 + ML 추론 파이프라인 관점)

[축 3 — 실시간 모바일 PvP 네트워크]
- 2인 실시간 대전의 표준 아키텍처 (서버 권위 vs P2P, 릴레이)
- 관리형 서비스 비교: Nakama, Photon, PlayFab, Firebase Realtime DB, 자체 WebSocket 서버
  — 무료 티어, 지연, 한국 리전 유무
- 이벤트 기반(초당 수 회 cast 이벤트) 게임이라는 전제에서 최소 비용 선택지

[축 4 — 시장·법적 리스크]
- 유사 게임/앱 사례 (모션 인식 대전, 카메라 기반 캐주얼 게임)의 성공·실패 요인
- 나루토 IP 사용의 법적 문제 — 상용화 시 리스크, 우회안(오리지널 세계관, 12지신 컨셉만 차용)
- 카메라 항시 사용 게임의 개인정보/심의 이슈 (한국 기준)

각 축은 서브에이전트로 병렬 조사하고, 종합 보고서에는 이후 goal들이 바로 쓸
"결정 권고" 섹션(추천 프레임워크, 추천 네트워크 스택, IP 리스크 대응)을 포함하라.
권고 근거가 되는 핵심 수치·출처는 반드시 명시. 조사 결과가 goal 02/03의 전제와
어긋나면 해당 goal 파일의 수정 제안을 종합 보고서에 적는다 (직접 수정 금지).
```

## 에이전트 활용

- deep-research 스킬 + 서브에이전트 4개 병렬 (축별 1개).
- 종합 후 핵심 결론(프레임워크·네트워크 선택)은 /codex 에 "이 권고에 반박하라"로
  교차검증시켜 확증 편향 제거.

## 완료 조건

- docs/research/ 에 축별 보고서 4개 + summary.md (전부 국문, 출처 링크 포함)
- summary.md에 goal 01~03이 인용할 "결정 권고" 3건 이상 — 각 권고는
  {결정, 대안, 근거 수치, 출처 2개 이상, 리스크} 5필드 필수

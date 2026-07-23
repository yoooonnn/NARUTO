# 축 4 — 시장·법적 리스크 조사

> 대상: 나루토 인(印) 인식 기반 카메라 모션 대전 게임
> 작성일: 2026-07-23 · 조사 방법: 웹 리서치(WebSearch/WebFetch)
> ⚠️ 법률 판단은 단정하지 않는다. 모든 IP·개인정보 결론은 **"전문 법률 자문 필요"** 전제.
> 수치 중 출처 없는 것은 `[가정치]`, 출처는 있으나 우리 케이스로의 확장 추론은 `[추정]`으로 표기.

---

## 핵심 결론

1. **나루토 IP 그대로 상용화는 리스크가 매우 높다.** 무료 배포조차 저작권자(일본 슈에이샤, 북미 Viz Media, 게임 라이선스 반다이남코)의 DMCA 테이크다운 대상이 되어 왔다. 특히 나루토 소재 게임 중 상용/유료가 아니어도 내려간 사례(팬게임 일반)와, **나루토 기반 Roblox 게임 "Shinobi Life 2"가 Viz Media의 DMCA로 삭제된 뒤 이름·비주얼 에셋을 모두 바꿔 "Shindo Life"로 리브랜딩해 생존한 직접 사례**가 존재한다. 우리 프로젝트의 "오리지널 세계관 + 12지신 수인(手印) 컨셉만 차용" 리브랜딩 방향은 이 생존 패턴과 일치하나, 잔여 리스크(캐릭터·기술명·시각적 유사성)는 여전하며 **출시 전 법률 자문 필수**. (근거: 상세 §2)

2. **카메라·모션 인식 캐주얼 대전이라는 형식 자체는 최근 대형 퍼블리셔가 검증 중이다.** Ubisoft가 *Just Dance 2026*에서 스마트폰 카메라 + 3D 인체 포즈 추정 ML을 온폰(on-phone) 구동하는 "Camera Controller"를 정식 출시했다(2025 베타 → 2026 정식). 즉 우리가 쓰려는 기술 스택(폰 카메라 + 온디바이스 포즈/포즈-핸드 ML)은 이미 상용 선례가 있다. 다만 Just Dance 개발팀조차 **머리카락 질감·체형에 따라 인식 점수가 흔들리는 포용성/정확도 문제**를 공개적으로 인정했다 — 우리 인(印) 손모양 인식도 동일한 편차 리스크를 안는다. (근거: 상세 §1)

3. **모션 게임의 구조적 실패 요인은 "피로·공간·촉각 부재"다.** 학계는 공중 제스처의 "고릴라 팔(gorilla arm)" 피로를 반복 검증했고, 카메라 모션 게임은 촉각 피드백 부재·연산 지연·인식 정확도가 재미와 지속 플레이를 위협한다. Kinect·Wii형 모션 게임의 초기 흥행 후 쇠퇴가 이 패턴의 대표 사례. **짧은 세션·인(印) 동작 최적화·앉아서/좁은 공간 플레이 지원**이 설계 필수. (근거: 상세 §1, §4)

4. **한국 심의·개인정보는 "온디바이스 처리 + 카메라 상시" 두 축으로 관리 가능하나 확인 주체가 명확해야 한다.** 게임물관리위원회 등급분류는 전체이용가~청소년이용불가 4단계이며, 모바일은 통상 구글플레이/앱스토어의 자체등급분류(연령 설문)로 받는다(청소년이용불가·아케이드 제외). 카메라 영상을 **기기 밖으로 전송·저장하지 않고 온디바이스에서만 처리**하면 개인정보 "수집" 성격이 약해질 여지가 있으나, 이는 법 해석 영역이라 **개인정보처리방침 고지 + 법률 자문**으로 확정해야 한다. 스토어(구글/애플)는 카메라 권한에 대해 개인정보처리방침·명시적 동의·데이터 안전(Data Safety)/프라이버시 라벨을 요구한다. (근거: 상세 §3)

---

## 상세

### §1. 카메라·모션 인식 기반 캐주얼 대전 게임 — 성공·실패 요인

**상용 선례 (기술 스택 검증됨)**
- **Just Dance 2026 "Camera Controller" (Ubisoft)**: 스마트폰 카메라로 전신을 추적. 개발팀은 "3D 인체 포즈 추정의 발전을 활용", "게임 심장부의 머신러닝 알고리즘", 자체 댄스 모션 DB로 학습이라고 설명. 별도 하드웨어 없이 무료 컨트롤러 앱만 요구. 2025 베타 → 2026 정식. 우리가 쓰려는 "폰 카메라 + 온디바이스 ML 포즈 인식" 방식의 직접 선례. ([Xbox Wire](https://news.xbox.com/en-us/2025/10/14/just-dance-2026-camera-controller/), [Ubisoft](https://www.ubisoft.com/en-us/game/just-dance/2026/news-updates/2UBGhF4xWMLAVVFMmTCWwn/revolutionising-motion-gaming-the-camera-controller-feature), 확인 2026-07-23)
  - **인식 정확도/포용성 리스크(공개 인정)**: 개발자 본인이 "머리카락 질감과 체형 때문에 일관된 점수를 얻기 어려웠다"고 언급. → 손 모양·조명·피부톤·손 크기 편차가 인(印) 인식 정확도에 직접 영향. 우리 축 1(정확도)과 직결. ([Xbox Wire](https://news.xbox.com/en-us/2025/10/14/just-dance-2026-camera-controller/), 확인 2026-07-23)
- **Nex Playground**: TV/거실용 카메라 모션 게임 플랫폼(Sky Live, Sony BRAVIA CAM 연동), 2023 예약판매. 카메라 모션 게임을 가족·캐주얼 시장에 포지셔닝하는 최근 시도. ([Financial Content/BusinessWire](https://markets.financialcontent.com/siliconvalley/article/bizwire-2023-7-13-preorders-for-nex-playground-go-live-transforming-family-time-in-the-living-room), 확인 2026-07-23)
- **Kinect (Xbox)**: Xbox가 Kinect 지원을 2021년경 종료 — 카메라 모션 게이밍의 초기 흥행 후 쇠퇴를 상징. Just Dance의 Camera Controller 구상도 "Kinect 종료" 이후 대안으로 시작됨. ([Xbox Wire](https://news.xbox.com/en-us/2025/10/14/just-dance-2026-camera-controller/), 확인 2026-07-23)

**성공 요인 (선례·연구에서 추출)**
- 별도 하드웨어 불필요(폰만) → 진입장벽 최소화 (Just Dance 사례).
- 온디바이스 실행으로 지연 최소화가 관건(연구: VR/모션 게임의 고연산·지연이 품질 위협). ([Wiley/Computer Animation & Virtual Worlds 2025](https://onlinelibrary.wiley.com/doi/full/10.1002/cav.70063), 확인 2026-07-23)

**실패 요인 (구조적)**
- **촉각 피드백 부재**: 제스처 인식은 물리 버튼의 촉각을 대체 못 해, 정밀 타격 요구 장르에서 약점. 인(印) 시퀀스처럼 "동작=명령"인 캐주얼 대전에는 상대적으로 적합. ([arXiv 2311.15361](https://arxiv.org/html/2311.15361v2), 확인 2026-07-23)
- **연산량·지연·인식 정밀도**가 재미와 편안함을 위협. ([Wiley 2025](https://onlinelibrary.wiley.com/doi/full/10.1002/cav.70063), 확인 2026-07-23)
- **인식 편차**(체형/외형/환경)로 인한 공정성 불만 (Just Dance 개발팀 인정 사례).

> `[추정]` 카메라 모션 캐주얼 대전은 "형식"은 검증됐지만, 승부의 공정성이 인식 정확도에 100% 의존한다는 점에서 리듬/댄스 게임보다 실패 민감도가 높다. 오인식이 곧 "졌다"로 이어지므로 축 1(인식 정확도)이 사업 성패의 병목.

### §2. 나루토 IP 사용의 법적 리스크

**권리 구조**
- 원저작권: 기시모토 마사시 / **슈에이샤(集英社)** (출판), 애니 제작 위원회. 북미 배급·라이선스 관리: **Viz Media**. 게임 라이선스: **반다이남코**. (업계 통념, 개별 계약 내용은 비공개)

**알려진 테이크다운/대응 사례**
- **Shinobi Life 2 (Roblox, RELL World) — 가장 직접적인 선례**: 나루토 기반 인기 게임이 **Viz Media의 DMCA 스트라이크로 삭제**됨. 이후 이름을 **Shindo Life**로 바꾸고 **비주얼 에셋까지 재구성/리브랜딩**하여 재출시·생존. → "나루토색을 지우면 살아남는다"는 실증. ([Distractify](https://www.distractify.com/p/what-happened-to-shinobi-life-2), [Pro Game Guides](https://progameguides.com/roblox/roblox-shinobi-life-2-deleted-for-copyright-issues/), 확인 2026-07-23)
- **팬게임 일반 (닌텐도 계열)**: *Pokémon Uranium*(9년 개발, 첫 주 150만 다운로드, **무료**)과 *AM2R*(메트로이드 2 리메이크)이 출시 직후 DMCA 테이크다운. → **무료·비영리라도 IP 침해면 내려간다**는 점 확인. 개발자가 직접 통지를 못 받은 경우에도 호스팅 사이트에 통지가 가서 배포 중단. ([GameSpot](https://www.gamespot.com/articles/pokemon-uranium-and-am2r-why-they-were-pulled-from/1100-6445792/), [Wikipedia: Pokémon Uranium](https://en.wikipedia.org/wiki/Pok%C3%A9mon_Uranium), [Den of Geek](https://www.denofgeek.com/games/nintendo-fan-games-mods-pokemon-uranium-am2r-metroid-project-m/), 확인 2026-07-23)

**무료 팬게임 vs 상용화 차이**
- `[추정]` 무료 배포가 "묵인 가능성"을 약간 높일 수는 있으나, 위 사례들은 **무료여도 테이크다운 대상**이었다. 상용화는 손해배상·라이선스 침해 주장의 여지를 크게 키운다. 법적 리스크의 차이는 "정도"이지 "유무"가 아님. **단, 이는 사례 기반 추정이며 확정 판단은 법률 자문 필요.**

**리브랜딩(오리지널 세계관 + 12지신 수인 컨셉 차용) 시 잔여 리스크**
- 12지신(子丑寅…)에 대응하는 손 인(印)은 **동양 전통·밀교 수인(mudra) 기반**의 공유 문화 요소일 가능성이 높아, 이 컨셉 자체만으로는 나루토 저작권과 무관할 여지가 있다. 그러나 **이는 법 해석 영역 — 단정 금지, 법률 자문 필요.**
- 잔여 리스크 요인(리브랜딩해도 남는 것):
  1. **캐릭터·의상·상징**(예: 특정 마을 문양, 헤어밴드) 유사성 — 반드시 제거.
  2. **기술/술기 명칭**("○○의 술", 차크라 등 고유 용어) — 오리지널 명칭으로 대체.
  3. **인(印) 시퀀스가 원작의 특정 술기 시퀀스를 그대로 복제**하는 경우 — 재구성 권장.
  4. **트레이드 드레스/전체적 인상**(look and feel)이 나루토를 연상시키는 정도 — 정성적 판단, 자문 영역.
- Shindo Life가 이름+비주얼을 모두 바꾸고도 살아남은 점은 "표면 요소 제거 + 오리지널 재구성"이 실무적 생존 전략임을 시사. ([Distractify](https://www.distractify.com/p/what-happened-to-shinobi-life-2), 확인 2026-07-23)

> ⚠️ **본 절의 어떤 문장도 법적 안전을 보장하지 않는다. 상용화·배포 결정 전 IP 전문 변호사 검토 필수.**

### §3. 카메라 상시 사용 앱의 개인정보·심의 이슈 (한국 기준)

**게임물관리위원회 등급분류**
- 등급: **전체이용가 / 12세 / 15세 / 청소년이용불가** 4단계. 평가 요소: 선정성·폭력성·범죄및약물·부적절한언어·사행성. ([namu.wiki 게임물관리위원회/심의 등급](https://namu.wiki/w/%EA%B2%8C%EC%9E%84%EB%AC%BC%EA%B4%80%EB%A6%AC%EC%9C%84%EC%9B%90%ED%9A%8C/%EC%8B%AC%EC%9D%98%20%EB%93%B1%EA%B8%89), [Toss 앱인토스 블로그](https://toss.im/apps-in-toss/blog/game_rating_classification), 확인 2026-07-23)
- **자체등급분류사업자 제도**: 문체부장관 지정 사업자가 자사 서비스 게임을 자체 등급분류. **청소년이용불가·아케이드 게임은 제외**(이들은 게임위 직접 심의). 지정은 3년 이내 기간. ([게임물관리위원회 자체등급분류](https://www.grac.or.kr/Institution/AutonomicGradePlan.aspx), [namu.wiki](https://namu.wiki/w/%EA%B2%8C%EC%9E%84%EB%AC%BC%EA%B4%80%EB%A6%AC%EC%9C%84%EC%9B%90%ED%9A%8C), 확인 2026-07-23)
- **모바일 실무**: 통상 구글플레이/앱스토어의 연령 등급 설문을 통해 자체등급분류로 등급을 받는다(청소년이용불가만 아니면). 대전 게임 폭력 표현 수위를 **전체이용가~15세 범위로 관리하면 게임위 직접 심의 없이 스토어 자체등급으로 출시 가능** `[추정 — 표현 수위에 따라 달라짐, 확인 주체: 퍼블리셔/자문]`. ([Toss](https://toss.im/apps-in-toss/blog/game_rating_classification), 확인 2026-07-23)

**개인정보보호법상 영상정보 처리**
- 개인정보보호법 **제25조**는 고정형·이동형 **영상정보처리기기**(CCTV·웨어러블 등)의 설치·운영을 규율. 이동형 영상정보처리기기 = 신체 착용/휴대하거나 이동체에 부착해 촬영하거나 **유·무선망으로 전송하는** 장치. ([법제처 제25조](https://www.law.go.kr/LSW//lsLawLinkInfo.do?lsJoLnkSeq=900079397&lsId=011357&chrClsCd=010202&print=print), [찾기쉬운 생활법령정보](https://www.easylaw.go.kr/CSP/CnpClsMain.laf?csmSeq=1257&ccfNo=2&cciNo=3&cnpClsNo=3), 확인 2026-07-23)
- **온디바이스 처리(전송·저장 없음)의 의미** `[추정]`: 카메라 프레임을 기기 내에서 실시간 추론에만 쓰고 **저장/전송하지 않으면**, 영상이 "수집·보관되는 개인정보"로 취급되지 않을 여지가 있어 리스크가 크게 낮아진다. 다만 (a) 이는 조문 해석 영역이고, (b) 이용자에게는 "카메라 영상은 기기 내에서만 처리되고 외부로 전송/저장되지 않음"을 **개인정보처리방침·권한 고지에 명확히** 표기해 신뢰·심의 대응을 확보해야 한다. **법 해석 확정은 법률 자문 필요.**

**스토어 정책 (카메라 권한)**
- **Google Play**: 카메라 등 민감 권한 요청 앱은 **스토어 등록 및 앱 내 개인정보처리방침**이 필수, **명시적 사용자 동의 플로우** 필요, Android 12+ 프라이버시 대시보드에 사용 목적 설명 노출 가능, **Data Safety(데이터 안전) 섹션** 신고 필요. 미준수 시 앱 제거 대상. ([Play Console Help](https://support.google.com/googleplay/android-developer/answer/14115180?hl=en), [TermsFeed: Camera Access](https://www.termsfeed.com/blog/privacy-policy-apps-camera-access/), 확인 2026-07-23)
- **App Store** `[추정 — 애플 정책 통념]`: `NSCameraUsageDescription`(권한 목적 문자열) 필수, 앱 프라이버시 "영양성분표(Nutrition Label)" 신고 필요. (본 조사에서 애플 1차 문서 미확보 — goal 11에서 확인 필요)

### §4. 모션 기반 게임의 접근성·피로도 이슈

- **고릴라 팔 증후군(Gorilla Arm Syndrome)**: 공중 제스처를 장시간 유지하면 팔 피로가 누적, 지속 사용을 저해. 지지대 없는 공중 입력의 근본 문제. Purdue 연구(2017)는 깊이 카메라로 24명이 팔을 수평으로 최대한 오래 드는 실험 등으로 정량화. ([Purdue Newsroom](https://www.purdue.edu/newsroom/archive/releases/2017/Q2/study-researches-gorilla-arm-fatigue-in-mid-air-computer-usage.html), [phys.org](https://phys.org/news/2017-05-gorilla-arm-fatigue-mid-air-usage.html), [VirtualRealityTimes](https://virtualrealitytimes.com/2017/05/11/research-studies-gorilla-arm-fatigue-in-vr-gaming/), 확인 2026-07-23)
- **완화 설계**: 팔 관절 주변에 워크스페이스를 배치한 적응형 3D UI가 장시간 작업 피로를 줄임 — 즉 **동작을 낮게·짧게·몸 가까이** 설계할수록 유리. ([ResearchGate: Dispelling the Gorilla Arm Syndrome](https://www.researchgate.net/publication/317174614_Dispelling_the_Gorilla_Arm_Syndrome_The_Viability_of_Prolonged_Gesture_Interactions), [Springer](https://link.springer.com/chapter/10.1007/978-3-319-57987-0_41), 확인 2026-07-23)
- **공간 요구**: 카메라가 상반신/손을 잡아야 하므로 일정 거리·조명 확보 필요. Just Dance류는 전신 공간을 요구하나, **인(印) 인식은 손·상반신 중심이라 좁은 공간·착석 플레이가 가능**하도록 설계하면 접근성 우위 `[추정]`.

> **접근성 설계 시사점**: (1) 매치를 짧게(수십 초~수 분), (2) 인(印) 동작을 가슴~얼굴 높이의 손 제스처로 한정해 팔을 오래 들지 않게, (3) 착석·좁은 공간 모드 제공, (4) 카메라 거부 시 폴백(버튼 입력 등) 필수.

---

## goal 06·11에 주는 시사점

### → goal 06 (비즈니스 모델)
1. **IP 전제**: "나루토 그대로 상용화 불가(리스크 매우 높음)"를 확정 전제로. **오리지널 세계관 + 12지신 수인 컨셉 차용** 리브랜딩안을 기본으로 BM 설계. 단 §2 잔여 리스크(캐릭터·용어·시퀀스·트레이드드레스) 제거를 BM 착수 조건으로 명시하고, **"법률 자문 통과 전 상용화 금지"**를 게이트로 박을 것.
2. **팬게임 무료안**: 무료라도 나루토색이 남으면 테이크다운 리스크(Uranium/AM2R 사례). 무료 포트폴리오/커뮤니티안조차 리브랜딩 이후로 두는 것이 안전.
3. **BM 형식 검증**: 카메라 모션 캐주얼 대전은 상용 선례(Just Dance) 있음 → 코스메틱(스킨/이펙트) 중심 권장안이 형식과 충돌하지 않음. 단 **승부 공정성이 인식 정확도에 의존**하므로 pay-to-win(인술 해금 판매)은 "인식 유불리 논란"과 겹쳐 특히 위험 — 코스메틱 우선 근거 강화.
4. **리텐션 게이트 지표**에 "기기별 ML 인식 실패율/오인식률"을 반드시 포함 — 이 게임 특유의 이탈 원인.

### → goal 11 (운영 준비)
1. **심의**: 폭력 표현을 전체이용가~15세로 관리하면 스토어 자체등급분류로 출시 가능성 `[추정]`. 청소년이용불가로 가면 게임위 직접 심의 필요. store-checklist.md에 "표현 수위 결정 → 등급 경로 분기" 항목 추가, 확인 주체 명시(퍼블리셔/자문).
2. **개인정보 고지**: "카메라 영상 온디바이스 처리, 외부 전송·저장 없음"을 개인정보처리방침·권한 안내·스토어 Data Safety/프라이버시 라벨에 **일관되게** 명시. 이 문구는 심의·스토어·이용자 신뢰 3중 대응의 핵심.
3. **스토어 요건**: Google Play — 카메라 권한 개인정보처리방침 + 명시적 동의 플로우 + Data Safety 신고 필수. App Store — 권한 목적 문자열 + 프라이버시 라벨 (애플 1차 문서 goal 11에서 확인 필요).
4. **권한 폴백**: 카메라 거부 시 폴백 플로우(§4)는 접근성 + 스토어 정책 양쪽에서 요구되므로 goal 11 구현 항목으로 확정.
5. **접근성 고지**: 팔 피로·공간 요구를 감안해 "짧은 세션·착석 가능·손 중심 동작" 설계를 튜토리얼/설정에 반영, 접근성 안내 문구 포함.

---

## 출처

모든 링크 확인일: **2026-07-23**

**축 1 — 유사 게임/기술**
- Xbox Wire, "Just Dance 2026 Camera Controller" — https://news.xbox.com/en-us/2025/10/14/just-dance-2026-camera-controller/
- Ubisoft, "Revolutionising Motion Gaming: The Camera Controller Feature" — https://www.ubisoft.com/en-us/game/just-dance/2026/news-updates/2UBGhF4xWMLAVVFMmTCWwn/revolutionising-motion-gaming-the-camera-controller-feature
- BusinessWire/FinancialContent, "Preorders for Nex Playground Go Live" — https://markets.financialcontent.com/siliconvalley/article/bizwire-2023-7-13-preorders-for-nex-playground-go-live-transforming-family-time-in-the-living-room
- Wiley, Computer Animation & Virtual Worlds (2025), Multi-User VR Game Based on Gesture Recognition — https://onlinelibrary.wiley.com/doi/full/10.1002/cav.70063
- arXiv 2311.15361, Ultra-Range Gesture Recognition using a Web-Camera — https://arxiv.org/html/2311.15361v2

**축 2 — IP 법적 리스크**
- Distractify, "What Happened to Shinobi Life 2 on Roblox" — https://www.distractify.com/p/what-happened-to-shinobi-life-2
- Pro Game Guides, "Roblox Shinobi Life 2 deleted for copyright issues" — https://progameguides.com/roblox/roblox-shinobi-life-2-deleted-for-copyright-issues/
- GameSpot, "Pokemon Uranium and AM2R: Why They Were Pulled from The Game Awards" — https://www.gamespot.com/articles/pokemon-uranium-and-am2r-why-they-were-pulled-from/1100-6445792/
- Wikipedia, "Pokémon Uranium" — https://en.wikipedia.org/wiki/Pok%C3%A9mon_Uranium
- Den of Geek, "The Nintendo Fan Games That Tried to Revitalize Pokémon, Metroid..." — https://www.denofgeek.com/games/nintendo-fan-games-mods-pokemon-uranium-am2r-metroid-project-m/

**축 3 — 한국 심의·개인정보**
- 게임물관리위원회, 자체등급분류 제도 — https://www.grac.or.kr/Institution/AutonomicGradePlan.aspx
- namu.wiki, 게임물관리위원회/심의 등급 — https://namu.wiki/w/%EA%B2%8C%EC%9E%84%EB%AC%BC%EA%B4%80%EB%A6%AC%EC%9C%84%EC%9B%90%ED%9A%8C/%EC%8B%AC%EC%9D%98%20%EB%93%B1%EA%B8%89
- Toss 앱인토스, "게임 출시 전, 꼭 알아야 하는 게임 등급분류" — https://toss.im/apps-in-toss/blog/game_rating_classification
- 법제처, 개인정보보호법 제25조 — https://www.law.go.kr/LSW//lsLawLinkInfo.do?lsJoLnkSeq=900079397&lsId=011357&chrClsCd=010202&print=print
- 찾기쉬운 생활법령정보, 영상정보처리기기 설치·운영 제한 — https://www.easylaw.go.kr/CSP/CnpClsMain.laf?csmSeq=1257&ccfNo=2&cciNo=3&cnpClsNo=3
- Google Play Console Help, Restricted Permissions — https://support.google.com/googleplay/android-developer/answer/14115180?hl=en
- TermsFeed, "Privacy Policy for Apps With Camera Access" — https://www.termsfeed.com/blog/privacy-policy-apps-camera-access/

**축 4 — 접근성·피로도**
- Purdue Newsroom (2017), "Study researches gorilla arm fatigue in mid-air computer usage" — https://www.purdue.edu/newsroom/archive/releases/2017/Q2/study-researches-gorilla-arm-fatigue-in-mid-air-computer-usage.html
- phys.org (2017), "Study researches 'gorilla arm' fatigue" — https://phys.org/news/2017-05-gorilla-arm-fatigue-mid-air-usage.html
- ResearchGate, "Dispelling the Gorilla Arm Syndrome" — https://www.researchgate.net/publication/317174614_Dispelling_the_Gorilla_Arm_Syndrome_The_Viability_of_Prolonged_Gesture_Interactions
- Springer, "Dispelling the Gorilla Arm Syndrome" — https://link.springer.com/chapter/10.1007/978-3-319-57987-0_41
- VirtualRealityTimes (2017), "Researchers Study Gorilla Arm Fatigue in VR Gaming" — https://virtualrealitytimes.com/2017/05/11/research-studies-gorilla-arm-fatigue-in-vr-gaming/

---

> **한계 명시**: (1) IP·개인정보 관련 모든 서술은 사례·조문 정리이며 법적 결론이 아니다 — 상용화 전 전문 자문 필수. (2) App Store 카메라 정책은 1차 문서 미확보로 `[추정]` 상태, goal 11에서 애플 공식 가이드라인 확인 필요. (3) ARPU·비용 등 정량 시장 데이터는 본 축 범위 밖(goal 06 deep-research에서 별도 수집). (4) 자체등급분류 사업자 지정 목록의 구글/애플 포함 여부는 게임위 페이지에서 명시 확인되지 않아 업계 통념으로 서술.

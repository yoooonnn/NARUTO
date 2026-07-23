# 축 3 — 네트워크 조사 (모바일 2인 실시간 PvP)

> 전제: 각자 로컬에서 카메라 인식, **영상 스트리밍 없음**. 초당 수 건의 JSON 이벤트(cast/state)만 교환.
> 1인 개발자, 최소 비용·최소 운영이 목표. 조사일: 2026-07-23.

---

## 핵심 결론

1. **아키텍처는 이미 옳다 — "호스트 권위 + 릴레이"가 이 워크로드의 정답이다.**
   2인 실시간 대전에서 P2P·전용 시뮬레이션 서버·매치메이커·메시지 브로커는 전부 과잉이다.
   한쪽이 권위 호스트가 되어 HP를 계산하고, 서버는 **게임 로직 없이 패킷만 중계하는 얇은 릴레이**면 충분하다.
   (PLAN.md의 host-authoritative 설계와 정확히 일치.)

2. **LAN을 넘어 인터넷 대전으로 가는 순간 릴레이는 "옵션"이 아니라 "필수"다.**
   모바일 기기는 통신사 NAT(CGNAT)·방화벽 뒤에 있어 직접 P2P 연결이 대부분 실패한다.
   릴레이 서버는 양쪽이 모두 *바깥으로* 연결만 하면 되게 만들어 NAT 문제를 통째로 우회한다. [1][3][5]

3. **저빈도·이벤트 기반 워크로드에서 "관리형 게임 백엔드(Photon·Nakama·PlayFab)"는 오히려 부적합하다.**
   이유 둘: (a) 이들의 클라이언트 SDK는 Unity/C#·JS 중심이라 **Python(OpenCV·MediaPipe) 앱과 궁합이 나쁘다**(공식 Python 클라이언트 부재), (b) 초당 수 건 수준 트래픽에는 과한 기능·과금 모델이다.
   → **얇은 WebSocket 릴레이**(방 코드 기반)가 비용·운영·언어 궁합 모두에서 최선.

4. **추천 스택**: 1순위 **Cloudflare Durable Objects**(방=DO 1개, 서버리스, 무료 티어로 사실상 $0, 운영 부담 최소), 2순위 **초경량 자체 WebSocket 릴레이**(Python `websockets`를 $5/월 소형 VPS 또는 fly.io Launch에). 근거는 아래.

---

## 상세

### 1. 표준 아키텍처: 서버 권위 vs P2P, 릴레이가 필요한 이유

| 방식 | 요지 | 2인 모바일 대전에서 |
|------|------|--------------------|
| **클라이언트-서버(권위)** | 모든 클라이언트가 서버에만 연결, 서버가 진실. 클라이언트는 **바깥으로 나가는 연결만** 필요 → 포트포워딩·방화벽 설정 불필요. 치팅 방지에 유리. [8][7] | 기본값. 단 "완전 시뮬레이션 서버"는 과함. |
| **P2P** | 한쪽이 호스트(=서버) 역할, 상대가 직접 연결. 호스트 회선 품질이 곧 게임 품질. 현대 실시간 게임에선 거의 안 씀. [2][8] | LAN에선 됨(PLAN의 현재 설계). 인터넷에선 NAT로 직결 실패. |
| **릴레이 서버** | 게임 로직 없이 패킷만 중계하는 경량 중간자. P2P의 NAT 연결 문제를 해결하는 표준 수단. 풀 권위 서버보다 훨씬 저렴. [3][5] | **인터넷 대전의 실질적 정답.** 호스트 권위 로직은 그대로 두고 전송만 릴레이가 담당. |

**NAT/릴레이 필요성**: 모바일은 통신사 CGNAT·방화벽 뒤라 두 기기가 서로의 공인 주소로 직접 연결하기 어렵다. 릴레이는 양쪽이 모두 릴레이로 *아웃바운드* 연결만 맺게 하여 이 문제를 우회한다. 릴레이는 "P2P의 잘 알려진 NAT 연결 문제를 중간자로서 해결한다"고 명시된다. [3][5]

> **이 프로젝트에의 함의**: PLAN.md는 이미 host-authoritative다. LAN(같은 Wi-Fi)에선 현재의 stdlib TCP 직결로 충분. **인터넷 대전을 원하는 순간** 릴레이 한 개만 추가하면 로직 변경 없이 확장된다.

---

### 2. 관리형/셀프호스팅 서비스 비교

| 서비스 | 무료 티어 | 예상 지연 | 한국 리전 | 1인 운영 부담 | Python 궁합 |
|--------|-----------|-----------|-----------|----------------|-------------|
| **Nakama (Heroic Labs)** | 오픈소스 셀프호스팅=SW 무료(인프라·운영 비용은 본인 부담). Heroic Cloud는 DAU 기반 유료, 소규모용 무료 티어 존재 [9][12] | 셀프호스팅 리전에 좌우 | 셀프호스팅이면 임의 리전 가능(직접 배포) | **높음**: DB(CockroachDB/Postgres)·서버 운영·모니터링 직접 [9] | 공식 Python 클라이언트 없음(주로 Unity/JS/Godot) |
| **Photon Realtime** | **20 CCU(개발 전용)**, 월 60GB. 상용은 100 CCU 1년 $95 등 [추정: 페이지 표기] [14] | 리전 근접 시 낮음 | **있음**(South Korea 리전 명시) [14] | 낮음(관리형) | C#/Unity 중심, 공식 Python SDK 사실상 없음 |
| **Photon Fusion** | **100 CCU 무료**(상용 사용 가능, 1앱 한정; 과거 20→100 상향) [11][10] | 리전 근접 시 낮음 | **있음**(Asia/South Korea 등) [10] | 낮음(관리형) | Unity 전용 성격 강함 → 본 Python 앱과 부적합 |
| **PlayFab (Microsoft/Azure)** | **2026-03 이후 대폭 축소**: 무료 Dev Mode가 평생 계정 1,000개로 제한(기존 10만 → 99% 축소). 신규 Foundation Mode는 Xbox 출시 등 자격 요건 게이팅 [16][15] | MPS 리전 기반 | Azure 리전 기반(별도 확인 필요) | 중간(관리형이나 제약·자격요건 복잡) | 게임 SDK 중심, Python 궁합 약함 |
| **Firebase Realtime Database** | 무료(Spark): **동시 접속 100**, 저장 1GB/전송 10GB 등 [18][17] | **~100ms**(턴제·저빈도엔 무난, 빠른 실시간엔 한계) [17] | 명시 리전 선택 제한적(US 등), 한국 근접 리전 별도 확인 | **낮음**(서버리스, 서버 운영 없음) | REST/스트리밍 가능하나 실시간 Python 궁합 보통(비공식 lib) |
| **자체 WebSocket — Cloudflare Durable Objects** | **무료 티어 넉넉**: DO 유료플랜에서 하루 10만 req 등, 저빈도엔 사실상 $0. WebSocket 1급 지원(hibernation), 수신 메시지 20:1 과금·송신/핑 무료 [19][21] | 엣지 분산 → **낮음**(전세계 근접) | Cloudflare 엣지 글로벌(한국 근접 PoP) | **매우 낮음**: 서버 없음, 방=DO 1개로 룸 추상화 딱 맞음 [19] | 클라는 표준 `websockets`로 접속(언어 무관). 서버 코드는 JS Worker 작성 필요 |
| **자체 WebSocket — fly.io / VPS** | **fly.io 무료 티어 폐지**(2024). 최소 Launch $5/월. WebSocket 장기 프로세스 지원, 도쿄 등 30+ 리전 [22][23] | 도쿄 리전이면 한국서 낮음 | 한국 리전 없음(도쿄가 최근접) [22] | **중간**: 배포·프로세스 관리 필요하나 코드는 순수 Python 유지 가능 | **최상**: 기존 stdlib/`websockets` Python 그대로 |

> **표 안 과금 주의(Cloudflare)**: "100 WebSocket 연결에 월 $409" 같은 수치가 인용되나, 이는 **상시 연결·고빈도** 가정이다. 본 워크로드(2인·초당 수 건·hibernation 활용)에선 무료 티어 안에 들어갈 가능성이 높다. [19]

---

### 3. 저빈도·이벤트 기반 워크로드 → 최소 비용·최소 운영 선택지

핵심 통찰: **이 트래픽(2인, 초당 수 건 JSON, 영상 없음)은 게임 백엔드의 어떤 기능도 필요로 하지 않는다.** 필요한 것은 "방 하나에 붙은 두 소켓 사이에서 줄 단위 JSON을 그대로 밀어주는 파이프" 하나뿐이다. 따라서:

- **관리형 게임 백엔드(Photon/Nakama/PlayFab)는 탈락**: 기능 과잉 + Python 클라이언트 부재로 통합 비용이 오히려 큼.
- **얇은 릴레이가 승자**: 상태·매치메이킹·리더보드 다 필요 없음. 호스트 권위 로직은 클라이언트(PLAN대로)에 그대로 둠.

---

### 4. 방 코드 기반 2인 매칭 (자동 매치메이킹 없이)

자동 매치메이킹을 쓰지 않는 표준 패턴은 확립되어 있다: **"방 개념 + 공유 가능한 방 코드"**. 한 명이 방을 만들고 코드를 받으면 상대에게 코드를 알려주고, 상대는 그 코드로 입장한다. [24][25]

구체 구현 사례:
- **Go + Gorilla WebSocket**: 최대 2명 정원의 프라이빗 방. 엔드포인트 2개 — 하나는 "방 생성", 하나는 "기존 방 입장(방 ID로)". [24]
- **Socket.IO `rooms`**: 서버가 방 단위로만 메시지를 브로드캐스트. 방 코드/링크를 공유해 같은 방에 모임. [24][25]
- **Nakama**: 매치메이킹을 쓰지 않는 유저를 위해 RPC로 public/private 매치를 직접 생성(payload로 구분). [25]
- **Cloudflare Durable Objects**: 방 코드 문자열 → DO 인스턴스 1개로 매핑하면, "방 코드가 곧 라우팅 키"가 되어 룸 관리가 자연스럽다. [19]

권장 흐름(본 프로젝트용): `host` → 릴레이가 6자리 코드 발급 → 화면에 코드 표시 → 상대가 `join <code>` → 릴레이가 같은 방의 두 소켓을 연결 → 이후 cast/state JSON을 그대로 중계. (PLAN의 `host`/`join <ip>`를 `join <code>`로 바꾸는 정도의 변경.)

---

## goal 03에 주는 시사점

### 1순위 추천 — **Cloudflare Durable Objects 릴레이 (방=DO)**
- **근거**:
  - 서버 운영이 사실상 없음(서버리스) → 1인 개발자 부담 최소. [19]
  - 방 코드 → DO 인스턴스 매핑이 룸 모델과 1:1로 맞아떨어짐. WebSocket 1급 지원 + hibernation. [19][21]
  - 무료 티어가 저빈도 2인 트래픽을 넉넉히 커버(하루 10만 req, 송신·핑 무료) → 사실상 $0. [19][21]
  - 엣지 글로벌 분산 → 한국서도 낮은 지연.
  - 클라이언트는 언어 무관(Python 표준 `websockets`로 접속) → 기존 Python 앱과 호환.
- **비용**: 릴레이가 아무 로직 없이 밀어주기만 하면 되므로, 서버 측 JS Worker 코드가 소량 필요하다는 점(Python이 아님)이 유일한 마찰. 그러나 코드량은 수십 줄 수준.

### 2순위(차선) — **초경량 자체 WebSocket 릴레이 (Python `websockets`, $5/월급 호스트)**
- **근거**:
  - **전 스택을 Python으로 유지** — PLAN의 stdlib 소켓 코드를 `websockets`(또는 그대로 TCP) 릴레이로 확장, 새 언어 학습 0. [22]
  - fly.io Launch($5/월, 도쿄 리전) 또는 임의 소형 VPS. 도쿄면 한국서 지연 낮음. [22][23]
  - 완전한 코드 소유·디버깅 용이. 릴레이 로직은 "방 코드로 두 소켓 짝짓고 줄 단위 중계" ~100줄.
- **트레이드오프**: 배포·상시 프로세스 관리라는 소량의 운영 부담(무료 아님). fly.io 무료 티어는 2024년 폐지. [22]

### 공통 지침
- **관리형 게임 백엔드(Photon/Nakama/PlayFab)는 이 워크로드에 권하지 않음.** Python 궁합·기능 과잉·(PlayFab의 경우) 2026 무료 티어 급축소 때문. 굳이 관리형을 쓴다면 한국 리전이 있는 Photon이 그나마 후보이나, Unity/C# 전제라 본 Python 앱엔 부적합.
- **LAN 대전만 필요하면** 아무것도 추가하지 말 것 — PLAN의 stdlib TCP 직결이 이미 최소 해답(YAGNI). 릴레이는 "인터넷 대전"이 실제 요구로 올라올 때만 도입.

---

## 출처

모두 2026-07-23 확인.

- [1] MY.GAMES, "Unity Realtime Multiplayer, Part 6: Game Network Topologies" — https://medium.com/my-games-company/unity-realtime-multiplayer-part-6-game-network-topologies-f99c412f8497
- [2] Fish-Net Docs, "Networking Models" — https://fish-networking.gitbook.io/docs/guides/high-level-overview/networking-models
- [3] Edgegap, "What Are Relay Servers for Multiplayer Games? A Peer-to-Peer Networking Guide" — https://edgegap.com/blog/what-are-relays-servers-for-multiplayer-games-a-peer-to-peer-networking-guide
- [5] Edgegap, "Authoritative Servers, Relays & Peer-To-Peer" — https://edgegap.com/blog/explainer-series-authoritative-servers-relays-peer-to-peer-understanding-networking-types-and-their-benefits-for-each-game-types
- [7] Hathora, "Peer-to-peer vs client-server architecture for multiplayer games" — https://blog.hathora.dev/peer-to-peer-vs-client-server-architecture/
- [8] Techtidesolutions, "Game Server Architecture Basics" — https://techtidesolutions.com/blog/game-server-architecture-basics/
- [9] Supercraft, "Nakama vs Managed Game Backend in 2026 (Self-Host or GSB?)" — https://supercraft.host/wiki/game-server-backend/nakama_open_source_vs_managed_backend/
- [12] Heroic Labs, "Heroic Cloud pricing and support" — https://heroiclabs.com/pricing/
- [10] Photon Engine Blog, "New: Free 100 CCU for Photon Fusion and Quantum Games" — https://blog.photonengine.com/new-free-100-ccu-for-photon-fusion-and-quantum-games/
- [11] Photon Fusion Pricing — https://www.photonengine.com/fusion/pricing
- [14] Photon Realtime Pricing — https://www.photonengine.com/realtime/pricing
- [15] Crux/Supercraft, "PlayFab Cut Free Tier 100K to 1K Users (March 2026)" — https://crux.supercraft.host/blog/playfab-cut-free-tier-99-percent-foundation-mode-fix-2026/
- [16] Microsoft Learn, "Billing for PlayFab Multiplayer Servers 2.0" — https://learn.microsoft.com/en-us/gaming/playfab/multiplayer/servers/billing-for-thunderhead
- [17] Paddo.dev, "Building Real-Time Multiplayer with Firebase: What Works and What Doesn't" — https://paddo.dev/blog/flutter-real-time-multiplayer-firebase/
- [18] Firebase Docs, "Realtime Database Limits" — https://firebase.google.com/docs/database/usage/limits
- [19] Cloudflare Docs, "Durable Objects — Pricing" — https://developers.cloudflare.com/durable-objects/platform/pricing
- [21] vask, "WebSockets on Cloudflare: Your Three Options in 2026" — https://vask.dev/alternatives/cloudflare-websockets
- [22] ExpressTech, "7 Fly.io Alternatives in 2026: Real Pricing After the Free Tier Died" — https://expresstech.io/7-fly-io-alternatives-in-2026-real-pricing-after-the-free-tier-died/
- [23] Runxbuild, "Fly.io Pricing in 2026" — https://www.runxbuild.com/blog/fly-io-pricing/
- [24] DEV, "Building a multiplayer game using WebSockets - Part 1" (+ go-chess-ws 예시) — https://dev.to/sauravmh/building-a-multiplayer-game-using-websockets-1n63 / https://github.com/romulodm/go-chess-ws
- [25] Heroic Labs Docs, "Creating a Lobby System" / Socket.IO Rooms — https://heroiclabs.com/docs/nakama/guides/concepts/lobby/ / https://socket.io/docs/v3/rooms/

# P2P 대전 (3단계) 계획

> **Phase 1~3 구현 완료** (`battle/`, `battle.py`). 아래는 설계 기록이며 작성 당시 기준이다. Phase 4는 미착수.

현황: 1단계(인 인식 — YOLO 이미지 + landmark KNN), 2단계(시퀀스 추적 → 술법 발동 + 분신 효과) 완료.
남은 것은 3단계 `battle/` 하나.

## 핵심 설계 원칙

- **영상은 네트워크로 보내지 않는다.** 각자 자기 카메라를 로컬에서 인식하고,
  이벤트(JSON 한 줄)만 주고받는다. 대역폭·지연·프라이버시 문제가 통째로 사라진다.
- **stdlib `socket` + TCP + newline-delimited JSON.** 2인 대전에 WebRTC·matchmaking
  서버·메시지 브로커는 전부 과잉. 한쪽이 host(listen), 다른 쪽이 join(connect).
- **호스트 권위(host-authoritative).** 양쪽 다 cast 이벤트만 보내고, HP 계산은
  호스트가 해서 state를 브로드캐스트. 양쪽이 각자 계산하다 어긋나는 문제를 원천 차단.

## Phase 1 — 배틀 코어 (네트워크 없음)

- `jutsu/jutsu_list.csv`에 `damage` 열 추가 (`jutsu_list.py`에서 같이 파싱).
- `battle/state.py`: `BattleState` — 플레이어 2명 HP(100), `apply_cast(player, jutsu)`
  → 데미지 반영, 승패 판정. dict 두 개면 충분.
- `battle/test_state.py`: assert self-check.

## Phase 2 — 네트워크 (stdlib만)

- `battle/net.py`: TCP 소켓, 한 줄 = JSON 하나. `host(port)` / `join(ip, port)`.
  수신은 스레드 하나 + `queue.Queue`. LAN 전제. ~100줄.
- 메시지는 두 종류면 끝: `{"type":"cast","jutsu":...}` (양쪽→호스트),
  `{"type":"state","hp":{...},"last_cast":...}` (호스트→게스트).
- loopback self-check (`battle/test_net.py`).

## Phase 3 — battle.py 앱

- `demo.py`의 인식+자동확정 루프를 재사용. 이 시점에 필요한 만큼만 함수로 추출
  (미리 리팩터링하지 않는다).
- 화면: 내 카메라 + 양쪽 HP바 + 상대가 발동한 술법 텍스트(+기존 분신 이펙트 재활용).
- 술법 발동 시 cast 이벤트 전송, state 수신 시 HP 갱신, HP 0 → 승패 표시.
- 실행: `python battle.py host` / `python battle.py join <ip>`.

## Phase 4 — 요청 생기면 그때 (지금은 YAGNI)

- 상대 영상 표시 (aiortc/WebRTC) — 텍스트+이펙트로 게임은 이미 성립.
- 방어/카운터, 차크라/쿨다운, 술법별 이펙트 추가.
- 인터넷 대전 (포트포워딩 또는 소형 릴레이).
- 술법 추가는 코드 수정 없이 `jutsu_list.csv` 행 추가로 계속 해결.

## 순서 요약

1 → 2 → 3은 각각 독립적으로 self-check 가능. Phase 1+2 합쳐 하루,
Phase 3 하루 정도 규모. Phase 4는 실제로 아쉬울 때까지 시작하지 않는다.

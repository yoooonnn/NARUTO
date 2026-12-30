"""goal 00b - PC 2인 LAN 대전. 각자 로컬에서 인을 인식하고, 이벤트(JSON)만 교환한다.
호스트 권위: HP 계산은 호스트만 하고 state를 게스트에 보낸다.

실행:  python battle.py host [--keys] [--cam N]            (먼저 실행)
       python battle.py join <호스트IP[:포트]> [--keys] [--cam N]

PC 1대 검증(웹캠 1개): 터미널 2개에서
       python battle.py host                      # 카메라 사용
       python battle.py join 127.0.0.1 --keys     # 카메라 없이 키보드로 인 입력

--keys 모드 인 입력: q=자 w=축 e=인 r=묘 t=진 y=사 u=오 i=미 o=신 p=유 a=술 s=해
  (분신술 = i y e, 호화구 = y i o s u e)
공통 키:  1/2/3 = 상대 표시 모드 (1=결과만, 2=상대 인 진행 표시, 3=진행 표시+술법 임박 예고)
          n = 재대결(호스트만), ESC = 종료
"""
import sys
import time

import cv2
import numpy as np

from battle.net import host, join
from battle.state import BattleState
from hand_seal.seals import DISPLAY_NAMES
from hand_seal.image_model import ensure_image_model
from hand_seal.text import load_font, put_text_kr
from jutsu.auto_confirm import AutoConfirmer
from jutsu.jutsu_list import JUTSU
from jutsu.tracker import SealSequenceTracker, match

IMAGE_MODEL_PATH = "models/yolo/train/weights/best.pt"
CONFIDENCE_THRESHOLD = 0.6
HOLD_SEC = 0.6
IDLE_RESET_SEC = 3.0
CAST_DISPLAY_SEC = 2.0
MODE_NAMES = {1: "1: 결과만", 2: "2: 상대 진행 표시", 3: "3: 진행 표시 + 예고"}
SEAL_KEYS = "qwertyuiopas"  # --keys 모드: 인덱스 0~11 인 입력
KEY_TO_SEAL = {ord(c): i for i, c in enumerate(SEAL_KEYS)}


def _short(i):
    return DISPLAY_NAMES[i].split(" ")[0]


def _imminent(opp_seq):
    """상대 시퀀스가 어떤 술법의 '마지막 인 하나 전'까지 왔는가."""
    s = tuple(opp_seq)
    return bool(s) and any(len(s) == len(j) - 1 and j[:len(s)] == s for j in JUTSU)


def _hp_bar(frame, x, y, w, hp, max_hp, color, label, font):
    cv2.rectangle(frame, (x, y), (x + w, y + 22), (60, 60, 60), -1)
    cv2.rectangle(frame, (x, y), (x + int(w * max(0.0, hp / max_hp)), y + 22), color, -1)
    return put_text_kr(frame, f"{label} {hp}", (x, y - 30), font, (255, 255, 255))


def main():
    args = sys.argv[1:]
    keys_mode = "--keys" in args
    if keys_mode:
        args.remove("--keys")
    cam_index = 0
    if "--cam" in args:
        i = args.index("--cam")
        cam_index = int(args[i + 1])
        del args[i:i + 2]
    if not args or args[0] not in ("host", "join") or (args[0] == "join" and len(args) < 2):
        print(__doc__)
        return
    me = 0 if args[0] == "host" else 1
    if me == 0:
        peer = host()
    else:
        # "IP" 또는 "IP:포트" (ngrok 등 터널은 포트가 매번 다름)
        addr, _, port = args[1].partition(":")
        peer = join(addr, int(port) if port else 7777)
    op = 1 - me

    if not keys_mode:
        # 카메라 모드에서만 필요한 무거운 의존성 - keys 모드는 모델 없이도 돈다
        from ultralytics import YOLO
        from hand_seal.hand_crop import HandCropper
        from hand_seal.pose import HandPoseDetector, hands_bbox
        image_clf = YOLO(ensure_image_model(IMAGE_MODEL_PATH))  # 없으면 GitHub Release에서 자동 다운로드
        detector = HandPoseDetector()
        cropper = HandCropper()
        cap = cv2.VideoCapture(cam_index)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    else:
        cap = None

    font = load_font()
    state = BattleState()
    tracker = SealSequenceTracker()
    confirmer = AutoConfirmer(HOLD_SEC, CONFIDENCE_THRESHOLD)

    display_mode = 3  # 플레이테스트에서 1/2/3 바꿔가며 비교 (docs/fun-validation.md)
    opp_seq = []
    cast_msg, cast_until = "", 0.0
    last_confirm_at = time.time()
    disconnected = False
    round_no = 0  # 재대결 세대 - 이전 판의 늦은 cast/seal이 새 판을 오염시키지 않게

    def _reset_my_seq():
        tracker.reset()
        peer.send({"type": "seal", "seq": [], "round": round_no})

    def _confirm_seal(label, now):
        """인 하나 확정 (카메라 자동확정/키 입력 공용). 술법 완성 시 발동까지."""
        nonlocal cast_msg, cast_until, last_confirm_at
        tracker.update(label)
        tracker.confirm()
        last_confirm_at = now
        peer.send({"type": "seal", "seq": tracker.sequence, "round": round_no})
        jutsu_name = match(tracker.sequence, JUTSU)
        if jutsu_name:
            if me == 0:
                state.apply_cast(0, jutsu_name)
                peer.send({"type": "state", "hp": state.hp,
                           "cast": {"player": 0, "jutsu": jutsu_name},
                           "winner": state.winner, "round": round_no})
            else:
                peer.send({"type": "cast", "jutsu": jutsu_name, "round": round_no})
            cast_msg, cast_until = f"내 발동: {jutsu_name}", now + CAST_DISPLAY_SEC
            confirmer.block_reconfirm(now)
            _reset_my_seq()

    try:
        while True:
            if keys_mode:
                frame = np.zeros((720, 1280, 3), dtype=np.uint8)
                raw_text = "키 입력 모드"
            else:
                ok, frame = cap.read()
                if not ok:
                    break
                frame = cv2.flip(frame, 1)
                clean_frame = frame.copy()  # collect.py와 같은 입력 분포 유지
                result = detector.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                detector.draw(frame, result)
                box = hands_bbox(result, frame.shape[1], frame.shape[0]) or cropper.crop_box(clean_frame)
                crop = clean_frame[box[1]:box[3], box[0]:box[2]] if box else clean_frame
                r = image_clf.predict(crop, verbose=False)[0]
                raw_label = int(r.names[r.probs.top1])
                confidence = float(r.probs.top1conf)
                raw_text = f"{DISPLAY_NAMES[raw_label]} ({confidence:.2f})"
            h, w = frame.shape[:2]
            now = time.time()

            # --- 수신 처리 (로컬 확정보다 먼저 - 동시 발동 시 먼저 도착한 입력 우선) ---
            while True:
                msg = peer.poll()
                if msg is None:
                    break
                try:
                    t = msg.get("type")
                    if t == "cast" and me == 0:  # 호스트: 게스트 cast를 권위 계산
                        if msg.get("round") != round_no:
                            continue  # 이전 판의 늦은 메시지
                        state.apply_cast(1, msg["jutsu"])
                        peer.send({"type": "state", "hp": state.hp,
                                   "cast": {"player": 1, "jutsu": msg["jutsu"]},
                                   "winner": state.winner, "round": round_no})
                        cast_msg, cast_until = f"상대 발동: {msg['jutsu']}", now + CAST_DISPLAY_SEC
                    elif t == "state" and me == 1:  # 게스트: 호스트가 계산한 HP 반영
                        state.hp = [int(msg["hp"][0]), int(msg["hp"][1])]
                        c = msg.get("cast")
                        if c and c["player"] == op:
                            cast_msg, cast_until = f"상대 발동: {c['jutsu']}", now + CAST_DISPLAY_SEC
                    elif t == "seal":
                        if msg.get("round") == round_no:
                            opp_seq = list(msg["seq"])
                    elif t == "restart":
                        round_no = int(msg["round"])
                        state.reset()
                        tracker.reset()
                        opp_seq = []
                        cast_msg = ""
                    elif t == "closed":
                        disconnected = True
                except (KeyError, TypeError, ValueError, IndexError):
                    continue  # 깨진/필드 빠진 메시지는 무시 - 루프를 죽이지 않는다

            # --- 내 인 확정 / 술법 발동 (카메라 모드 자동확정, keys 모드는 키 핸들러에서) ---
            if state.winner is None and not disconnected:
                if not keys_mode:
                    confirmed = confirmer.update(raw_label, confidence, now)
                    if confirmed is not None:
                        _confirm_seal(confirmed, now)
                if tracker.sequence and now - last_confirm_at >= IDLE_RESET_SEC:
                    _reset_my_seq()

            # --- 렌더 ---
            frame = _hp_bar(frame, 20, 46, 400, state.hp[me], state.max_hp, (0, 200, 0), "나", font)
            frame = _hp_bar(frame, w - 420, 46, 400, state.hp[op], state.max_hp, (0, 0, 220), "상대", font)
            frame = put_text_kr(frame, raw_text, (20, 84), font, (0, 255, 255))
            frame = put_text_kr(frame, "내 인: " + " > ".join(_short(i) for i in tracker.sequence),
                                (20, 124), font, (255, 255, 0))
            if display_mode >= 2 and opp_seq:
                frame = put_text_kr(frame, "상대 인: " + " > ".join(_short(i) for i in opp_seq),
                                    (w - 420, 84), font, (0, 160, 255))
            if display_mode == 3 and _imminent(opp_seq):
                frame = put_text_kr(frame, "!! 상대 술법 임박 !!", (w - 420, 124), font, (0, 0, 255))
            if now < cast_until:
                frame = put_text_kr(frame, cast_msg, (20, 170), font, (0, 0, 255))
            if disconnected:
                frame = put_text_kr(frame, "상대 연결 끊김 - ESC로 종료", (20, 210), font, (0, 0, 255))
            if state.winner is not None:
                text = "승리!" if state.winner == me else "패배..."
                frame = put_text_kr(frame, text + "  (호스트가 n 누르면 재대결)",
                                    (w // 2 - 220, h // 2 - 30), font, (0, 215, 255))
            if keys_mode:
                legend = "  ".join(f"{c}={_short(i)}" for i, c in enumerate(SEAL_KEYS))
                frame = put_text_kr(frame, legend, (20, h - 90), font, (180, 180, 180))
            frame = put_text_kr(frame, f"표시 모드 {MODE_NAMES[display_mode]}", (20, h - 50), font, (200, 200, 200))

            cv2.imshow(f"battle - {'host' if me == 0 else 'guest'}", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == 27:  # ESC
                break
            if key in (ord("1"), ord("2"), ord("3")):
                display_mode = key - ord("0")
            elif key == ord("n") and me == 0:  # 재대결은 호스트만
                round_no += 1
                state.reset()
                tracker.reset()
                opp_seq = []
                cast_msg = ""
                peer.send({"type": "restart", "round": round_no})
            elif keys_mode and key in KEY_TO_SEAL and state.winner is None and not disconnected:
                _confirm_seal(KEY_TO_SEAL[key], now)
    finally:
        peer.close()
        if cap is not None:
            cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

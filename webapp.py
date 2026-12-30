"""웹앱 대전 서버 - 폰/PC 브라우저가 클라이언트, 인식은 이 서버(PC)에서 실행.
브라우저가 카메라 프레임(JPEG)을 WebSocket으로 올리면 서버가 인 인식 + 게임 판정(서버 권위)
후 상태를 돌려준다. 카메라가 없는 쪽은 화면의 인 버튼으로 입력.

실행:   python webapp.py              # http://localhost:8000
폰 접속: ngrok http 8000  →  나온 https 주소를 폰 브라우저로 열기 (카메라 권한은 https 필수)
PC 접속: http://localhost:8000

ponytail: 프레임을 서버로 올리는 씬클라이언트 구조는 플레이테스트용 -
온디바이스 인식(폰에서 직접)은 goal 02에서 한다. ngrok 주소를 아는 사람은 누구나
접속 가능하므로 테스트 동안만 터널을 연다.
"""
import asyncio
import json
import threading
import time

import cv2
import numpy as np
from aiohttp import WSMsgType, web
from ultralytics import YOLO

from battle.state import BattleState
from hand_seal.hand_crop import HandCropper
from hand_seal.pose import HandPoseDetector, hands_bbox
from hand_seal.seals import DISPLAY_NAMES
from hand_seal.image_model import ensure_image_model
from jutsu.auto_confirm import AutoConfirmer
from jutsu.jutsu_list import JUTSU
from jutsu.tracker import SealSequenceTracker, match

IMAGE_MODEL_PATH = "models/yolo/train/weights/best.pt"
CONFIDENCE_THRESHOLD = 0.6
HOLD_SEC = 0.6
IDLE_RESET_SEC = 3.0
CAST_DISPLAY_SEC = 2.0
PORT = 8000

_predict_lock = threading.Lock()  # YOLO predict는 스레드 안전 보장이 없어 직렬화


def _short(i):
    return DISPLAY_NAMES[i].split(" ")[0]


def _imminent(seq):
    s = tuple(seq)
    return bool(s) and any(len(s) == len(j) - 1 and j[:len(s)] == s for j in JUTSU)


class Player:
    def __init__(self, ws):
        self.ws = ws
        self.detector = HandPoseDetector()  # mediapipe는 플레이어별 인스턴스 (busy로 직렬 처리)
        self.confirmer = AutoConfirmer(HOLD_SEC, CONFIDENCE_THRESHOLD)
        self.tracker = SealSequenceTracker()
        self.label_text = "-"
        self.last_confirm_at = time.time()
        self.busy = False


class Game:
    def __init__(self):
        self.model = YOLO(ensure_image_model(IMAGE_MODEL_PATH))  # 없으면 GitHub Release에서 자동 다운로드
        self.cropper = HandCropper()
        self.state = BattleState()
        self.players = {}  # idx(0/1) -> Player
        self.last_cast = None  # (player_idx, jutsu_name, at)

    def reset(self):
        self.state.reset()
        self.last_cast = None
        for p in self.players.values():
            p.tracker.reset()
            p.last_confirm_at = time.time()


def process_frame(game, player, data):
    """스레드풀에서 실행. 반환: 새로 확정된 인 인덱스 또는 None."""
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return None
    frame = cv2.flip(img, 1)  # collect.py 학습 분포와 같은 미러 방향
    result = player.detector.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    box = hands_bbox(result, frame.shape[1], frame.shape[0]) or game.cropper.crop_box(frame)
    crop = frame[box[1]:box[3], box[0]:box[2]] if box else frame
    with _predict_lock:
        r = game.model.predict(crop, verbose=False)[0]
    raw = int(r.names[r.probs.top1])
    conf = float(r.probs.top1conf)
    player.label_text = f"{DISPLAY_NAMES[raw]} ({conf:.2f})"
    return player.confirmer.update(raw, conf, time.time())


def view_for(game, idx):
    p = game.players[idx]
    opp = game.players.get(1 - idx)
    cast = ""
    if game.last_cast and time.time() - game.last_cast[2] < CAST_DISPLAY_SEC:
        who = "내 발동" if game.last_cast[0] == idx else "상대 발동"
        cast = f"{who}: {game.last_cast[1]}"
    return {
        "type": "state",
        "you": idx,
        "label": p.label_text,
        "my_seq": [_short(i) for i in p.tracker.sequence],
        "opp_seq": [_short(i) for i in opp.tracker.sequence] if opp else [],
        "opp_imminent": _imminent(opp.tracker.sequence) if opp else False,
        "hp": game.state.hp,
        "max_hp": game.state.max_hp,
        "winner": game.state.winner,
        "cast": cast,
        "opponent_connected": opp is not None,
    }


async def broadcast(game):
    for idx, p in list(game.players.items()):
        try:
            await p.ws.send_json(view_for(game, idx))
        except (ConnectionError, RuntimeError):
            pass  # 끊긴 소켓은 핸들러 종료 쪽에서 정리


async def confirm_seal(game, idx, label):
    """인 하나 확정 (카메라/버튼 공용). 술법 완성 시 서버 권위로 발동."""
    p = game.players[idx]
    now = time.time()
    p.tracker.update(int(label))
    p.tracker.confirm()
    p.last_confirm_at = now
    jutsu_name = match(p.tracker.sequence, JUTSU)
    if jutsu_name:
        game.state.apply_cast(idx, jutsu_name)
        game.last_cast = (idx, jutsu_name, now)
        p.confirmer.block_reconfirm(now)
        p.tracker.reset()
    await broadcast(game)


async def ws_handler(request):
    game = request.app["game"]
    ws = web.WebSocketResponse(max_msg_size=512 * 1024)
    await ws.prepare(request)

    if len(game.players) >= 2:
        await ws.send_json({"type": "full"})
        await ws.close()
        return ws
    idx = 0 if 0 not in game.players else 1
    game.players[idx] = Player(ws)
    p = game.players[idx]
    await broadcast(game)

    loop = asyncio.get_running_loop()
    try:
        async for msg in ws:
            if msg.type == WSMsgType.BINARY:
                if p.busy:
                    continue  # 이전 프레임 처리 중이면 드롭 (지연 누적 방지)
                p.busy = True
                try:
                    confirmed = await loop.run_in_executor(None, process_frame, game, p, msg.data)
                finally:
                    p.busy = False
                if confirmed is not None and game.state.winner is None:
                    await confirm_seal(game, idx, confirmed)
                else:
                    try:
                        await ws.send_json(view_for(game, idx))  # 인식 라벨 갱신
                    except (ConnectionError, RuntimeError):
                        break
            elif msg.type == WSMsgType.TEXT:
                try:
                    m = json.loads(msg.data)
                    t = m.get("type")
                    if t == "seal" and game.state.winner is None:
                        await confirm_seal(game, idx, int(m["idx"]) % len(DISPLAY_NAMES))
                    elif t == "restart" and idx == 0:  # 재대결은 P0(먼저 접속한 쪽)만
                        game.reset()
                        await broadcast(game)
                except (ValueError, KeyError, TypeError):
                    continue  # 깨진 메시지 무시
            elif msg.type == WSMsgType.ERROR:
                break
    finally:
        if game.players.get(idx) is p:
            del game.players[idx]
        await broadcast(game)
    return ws


async def idle_ticker(app):
    """인 시퀀스 방치 리셋 + 발동 문구 만료를 주기적으로 반영."""
    game = app["game"]
    try:
        while True:
            await asyncio.sleep(0.5)
            now = time.time()
            changed = False
            for p in game.players.values():
                if p.tracker.sequence and now - p.last_confirm_at >= IDLE_RESET_SEC:
                    p.tracker.reset()
                    changed = True
            if changed or (game.last_cast and 0 < now - game.last_cast[2] - CAST_DISPLAY_SEC < 1.0):
                await broadcast(game)
    except asyncio.CancelledError:
        pass


async def on_startup(app):
    app["ticker"] = asyncio.create_task(idle_ticker(app))


async def on_cleanup(app):
    app["ticker"].cancel()


def main():
    app = web.Application()
    app["game"] = Game()
    app.router.add_get("/ws", ws_handler)
    app.router.add_get("/", lambda r: web.FileResponse("web/index.html"))
    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)
    print(f"http://localhost:{PORT}  (폰 공유: ngrok http {PORT})")
    web.run_app(app, port=PORT, print=None)


if __name__ == "__main__":
    main()

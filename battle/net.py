"""TCP + 한 줄 = JSON 하나. 2인 전용 - host()가 listen, join()이 connect.
수신은 백그라운드 스레드가 큐에 쌓고, 앱 루프는 poll()로 가져간다. LAN 전제."""
import json
import queue
import socket
import threading

PORT = 7777
MAX_LINE = 65536  # 비정상적으로 큰 한 줄은 연결 종료 취급


class Peer:
    def __init__(self, sock):
        self._sock = sock
        self._reader = sock.makefile("r", encoding="utf-8")
        self._inbox = queue.Queue()
        threading.Thread(target=self._recv_loop, daemon=True).start()

    def _recv_loop(self):
        try:
            while True:
                line = self._reader.readline(MAX_LINE)
                if not line or (len(line) >= MAX_LINE and not line.endswith("\n")):
                    break
                line = line.strip()
                if line:
                    self._inbox.put(json.loads(line))
        except (OSError, ValueError):
            pass
        self._inbox.put({"type": "closed"})  # 연결 종료/오류 표식

    def send(self, msg):
        try:
            self._sock.sendall((json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8"))
        except OSError:
            # 수신 스레드가 아직 EOF를 못 봤어도 앱이 끊김을 알 수 있게
            self._inbox.put({"type": "closed"})

    def poll(self):
        """대기 없이 다음 메시지 dict, 없으면 None."""
        try:
            return self._inbox.get_nowait()
        except queue.Empty:
            return None

    def close(self):
        try:
            self._sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self._sock.close()


def host(port=PORT):
    """상대가 접속할 때까지 블록. 반환: Peer"""
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
    srv.listen(1)
    print(f"상대 접속 대기 중... (포트 {port})")
    sock, addr = srv.accept()
    srv.close()
    print(f"접속됨: {addr[0]}")
    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    return Peer(sock)


def join(ip, port=PORT):
    sock = socket.create_connection((ip, port))
    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    return Peer(sock)

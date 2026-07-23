"""Loopback self-check. 실행: python -m battle.test_net"""
import threading
import time

from battle.net import host, join

TEST_PORT = 17777


def _wait(peer, timeout=2.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        msg = peer.poll()
        if msg is not None:
            return msg
        time.sleep(0.01)
    raise AssertionError("timeout: 메시지 안 옴")


def main():
    result = {}
    t = threading.Thread(target=lambda: result.update(peer=host(port=TEST_PORT)))
    t.start()
    time.sleep(0.2)
    guest = join("127.0.0.1", port=TEST_PORT)
    t.join()
    h = result["peer"]

    guest.send({"type": "cast", "jutsu": "분신술"})
    assert _wait(h) == {"type": "cast", "jutsu": "분신술"}

    h.send({"type": "state", "hp": [100, 85]})
    assert _wait(guest)["hp"] == [100, 85]

    guest.close()
    assert _wait(h)["type"] == "closed"
    h.close()
    print("ok")


if __name__ == "__main__":
    main()

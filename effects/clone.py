"""분신술 효과 - effects.segment로 뽑은 사람 마스크를 좌우로 복제해서 합성."""
import numpy as np


def apply_clone(frame_bgr, mask, offsets=(-260, 0, 260)):
    """mask(255=사람) 부분을 좌우로 offsets만큼 옮겨 복제, 원본 위치가 맨 위에 오도록 합성."""
    h, w = frame_bgr.shape[:2]
    person = np.where(mask[..., None] > 0, frame_bgr, 0)
    canvas = frame_bgr.copy()

    for dx in offsets:
        if dx == 0:
            continue
        shifted_person = np.zeros_like(person)
        shifted_mask = np.zeros_like(mask)
        if dx > 0:
            shifted_person[:, dx:] = person[:, :w - dx]
            shifted_mask[:, dx:] = mask[:, :w - dx]
        else:
            shifted_person[:, :w + dx] = person[:, -dx:]
            shifted_mask[:, :w + dx] = mask[:, -dx:]
        canvas = np.where(shifted_mask[..., None] > 0, shifted_person, canvas)

    return np.where(mask[..., None] > 0, person, canvas)

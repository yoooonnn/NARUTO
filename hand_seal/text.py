import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# OpenCV putText는 한글을 그리지 못해서 PIL로 대체 렌더링
_FONT_CANDIDATES = [
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",  # macOS
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",  # linux (nanum 설치 시)
    "malgun.ttf",  # windows
]


def load_font(size=32):
    for path in _FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()  # 한글 미지원, 최후 폴백


def put_text_kr(frame_bgr, text, org, font, color=(0, 255, 0)):
    img = Image.fromarray(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB))
    ImageDraw.Draw(img).text(org, text, font=font, fill=(color[2], color[1], color[0]))
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)

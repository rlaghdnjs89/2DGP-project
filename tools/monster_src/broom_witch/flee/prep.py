"""user_flee.png(초록 배경 도망 그림)를 투명으로 바꾸고 워터마크를 지운 뒤, PixelLab에 넣을 흰 배경 이미지를 만든다."""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from key_user import key, keep_big  # noqa: E402

im = key(os.path.join(HERE, 'user_flee.png'))
# 오른쪽 아래 반짝이 워터마크
p = im.load()
for y in range(620, 700):
    for x in range(880, 960):
        p[x, y] = (0, 0, 0, 0)
print(keep_big(im, 400))
im = im.crop(im.getbbox())
im.save(os.path.join(HERE, 'user_flee_keyed.png'))
pad = 24
white = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2), (255, 255, 255, 255))
white.alpha_composite(im, (pad, pad))
white.convert('RGB').save(os.path.join(HERE, 'user_flee_on_white.png'))
print(im.size)

"""투구 뿔 두 개를 위로 늘린다. 밑동(base) 행은 고정하고 끝~밑동 구간을 세로로 nearest 확대해 끝 모양/테이퍼를 유지한다.
사용: python longer_horns.py in.png out.png [왼뿔추가px] [오른뿔추가px]"""
import sys
from PIL import Image

PAD = 8  # 캔버스 위쪽 여백 추가
# (x0, x1, 끝 y, 밑동 y) — 원본 256x148 좌표
HORNS = [(108, 118, 7, 19), (119, 129, 4, 16)]

src, dst = sys.argv[1], sys.argv[2]
extra = [int(sys.argv[3]) if len(sys.argv) > 3 else 6, int(sys.argv[4]) if len(sys.argv) > 4 else 7]
im = Image.open(src).convert('RGBA')
out = Image.new('RGBA', (im.width, im.height + PAD), (0, 0, 0, 0))
out.alpha_composite(im, (0, PAD))
sp, dp = im.load(), out.load()
for (x0, x1, tip, base), e in zip(HORNS, extra):
    L = base - tip
    NL = L + e
    for x in range(x0, x1):
        for y in range(tip, base):
            dp[x, y + PAD] = (0, 0, 0, 0)
        for j in range(NL):
            dp[x, base + PAD - NL + j] = sp[x, tip + (j * L) // NL]
out.crop(out.getbbox())
out.save(dst)
print(out.size, out.getbbox())

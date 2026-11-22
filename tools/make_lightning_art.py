"""스테이지 1 매복을 클리어한 뒤 빗속 하늘에 치는 번개 그림을 만든다.

- assets/bg/lightning_0~2.png: 위에서 아래로 갈라지며 내리치는 번개 줄기. 아래쪽은 빗안개 속으로 흐려진다.
- assets/bg/lightning_glow.png: 번개가 칠 때 배경 위에 겹치는 빛. 하늘 쪽이 가장 밝다.

python tools/make_lightning_art.py
"""
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
BG = ROOT / 'assets' / 'bg'

W, H = 110, 210
CORE = (245, 248, 255)
INNER = (175, 200, 255)
OUTER = (110, 140, 230)
GLOW_COLOR = (205, 218, 255)
# 아래쪽 이 비율 구간에서 번개가 빗안개 속으로 흐려진다.
FADE_FROM = 0.6


def line(mask, a, b):
    (x0, y0), (x1, y1) = a, b
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(steps + 1):
        x = round(x0 + (x1 - x0) * i / steps)
        y = round(y0 + (y1 - y0) * i / steps)
        if 0 <= x < W and 0 <= y < H:
            mask.putpixel((x, y), 255)


def zigzag(rng, start, length, drift, step_range, jitter):
    points = [start]
    x, y = start
    while y < start[1] + length:
        y += rng.randint(*step_range)
        x += rng.randint(-jitter, jitter) + drift
        points.append((x, y))
    return points


def bolt(seed, out):
    rng = random.Random(seed)
    main_core = Image.new('L', (W, H), 0)
    branch_core = Image.new('L', (W, H), 0)
    drift = rng.choice((-1, 1))
    trunk = zigzag(rng, (W // 2 - drift * 15, 0), H, drift, (5, 12), 9)
    for a, b in zip(trunk, trunk[1:]):
        line(main_core, a, b)
        # 줄기는 2px 굵기로 그린다.
        line(main_core, (a[0] + 1, a[1]), (b[0] + 1, b[1]))
    for _ in range(rng.randint(2, 3)):
        start = trunk[rng.randint(2, len(trunk) // 2)]
        side = rng.choice((-1, 1))
        twig = zigzag(rng, start, rng.randint(40, 95), side * 3, (5, 10), 5)
        for a, b in zip(twig, twig[1:]):
            line(branch_core, a, b)
    core = ImageChops.lighter(main_core, branch_core)
    inner = core.filter(ImageFilter.MaxFilter(3))
    outer = inner.filter(ImageFilter.MaxFilter(5))
    image = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for mask, color, alpha in ((outer, OUTER, 80), (inner, INNER, 200), (core, CORE, 255)):
        layer = Image.new('RGBA', (W, H), color + (alpha,))
        image.paste(layer, (0, 0), mask)
    pixels = image.load()
    for y in range(H):
        u = y / (H - 1)
        if u <= FADE_FROM:
            continue
        keep = 1 - (u - FADE_FROM) / (1 - FADE_FROM)
        for x in range(W):
            r, g, b, a = pixels[x, y]
            pixels[x, y] = (r, g, b, round(a * keep))
    image.save(out)


def glow(out):
    h = 180
    image = Image.new('RGBA', (1, h))
    for y in range(h):
        # 위(작은 y)가 가장 밝고 땅 쪽은 옅게 남는다.
        u = y / (h - 1)
        image.putpixel((0, y), GLOW_COLOR + (round(255 * (1 - 0.75 * u)),))
    image.save(out)


def main():
    for i, seed in enumerate((7, 21, 44)):
        bolt(seed, BG / f'lightning_{i}.png')
    glow(BG / 'lightning_glow.png')


if __name__ == '__main__':
    main()

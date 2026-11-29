"""스테이지 2 발판 등반에서 아래에서 치솟는 전기의 그림을 만든다.

실행: python tools/make_rift_electric_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

- rift_electric_body.png: 전기 바다 속. 보랏빛 플라스마 위로 갈라지는 번개 줄기가 흐르는 256x160 타일 8프레임. 가로세로로 이어 붙는다.
- rift_electric_surface.png: 전기의 윗면. 하얗게 달아오른 물결선과 그 위로 튀는 잔 번개 가지, 아래로 몸통에 녹아드는 띠. 320x48 타일 8프레임.
- rift_electric_glow.png: 윗면 위로 번지는 보랏빛. 1x40을 화면 폭으로 늘려 그린다.
게임은 2배로 그린다(chunk_manager.RiftElectric).
"""
import math
import os
import random

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(TOOLS, '..', 'assets', 'map')
FRAMES = 8
# 어두운 보라에서 흰색까지. 중간 보스 마녀의 전기와 같은 자홍 계열이다.
RAMP = [(18, 6, 34), (36, 10, 64), (62, 18, 108), (96, 30, 160), (140, 56, 214), (190, 100, 255), (236, 170, 255), (255, 236, 255)]
BODY_W, BODY_H = 256, 160
SURF_W, SURF_H = 320, 48
# 윗면 물결선이 놓이는 줄(위에서). 그 위는 튀는 번개, 아래는 몸통으로 녹아드는 띠다.
SURF_LINE = 20


def periodic_noise(seed, waves):
    """가로세로로 이어 붙는 사인파 합. (x, y, 프레임) -> -1~1."""
    rng = random.Random(seed)
    terms = []
    for _ in range(waves):
        kx = rng.randint(1, 4)
        ky = rng.randint(1, 3)
        kt = rng.choice((-1, 1)) * rng.randint(1, 2)
        terms.append((kx, ky, kt, rng.uniform(0, 2 * math.pi), rng.uniform(0, 2 * math.pi)))

    def f(x, y, t, w, h):
        # 가로와 세로 사인을 곱해 사선 띠 대신 덩어리 무늬가 생기게 한다.
        total = 0
        for kx, ky, kt, ph, pv in terms:
            total += (math.sin(2 * math.pi * (kx * x / w + kt * t / FRAMES) + ph)
                      * math.cos(2 * math.pi * (ky * y / h - kt * t / FRAMES) + pv))
        return 2 * total / waves
    return f


def put(px, w, h, x, y, color, alpha=255, wrap_y=True):
    x = int(x) % w
    y = int(y) % h if wrap_y else int(y)
    if 0 <= y < h:
        px[x, y] = (*color, alpha)


def bolt(rng, px, w, h, x, y, angle, length, wrap_y=True, depth=0):
    """(x, y)에서 angle 쪽으로 꺾이며 뻗는 번개 한 줄기. 하얀 심과 그 둘레의 보랏빛, 이따금 곁가지를 친다."""
    for i in range(length):
        # 큰 방향은 지키면서 마디마다 크게 꺾여 지그재그로 뻗는다.
        step = angle + rng.uniform(-1.0, 1.0)
        x += math.cos(step) * 1.8
        y += math.sin(step) * 1.8
        hot = i < length * 0.55
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = int(x + dx) % w, int(y + dy)
            if wrap_y:
                ny %= h
            if 0 <= ny < h and px[nx, ny][:3] in (RAMP[0], RAMP[1], RAMP[2], RAMP[3]):
                put(px, w, h, x + dx, y + dy, RAMP[5] if hot else RAMP[4], 245, wrap_y)
        put(px, w, h, x, y, RAMP[7] if hot else RAMP[6], 255, wrap_y)
        if depth < 1 and rng.random() < 0.06:
            bolt(rng, px, w, h, x, y, angle + rng.choice((-1, 1)) * rng.uniform(0.6, 1.2), rng.randint(6, 16), wrap_y, depth + 1)


def body_frames():
    base = periodic_noise(3, 4)
    fine = periodic_noise(17, 6)
    frames = []
    for t in range(FRAMES):
        img = Image.new('RGBA', (BODY_W, BODY_H))
        px = img.load()
        for y in range(BODY_H):
            for x in range(BODY_W):
                v = 0.75 * base(x, y, t, BODY_W, BODY_H) + 0.25 * fine(x, y, t, BODY_W, BODY_H)
                level = 1 + (v + 1) * 1.3
                # 경계에서는 체크 무늬로 섞어 픽셀 그림답게 한다.
                level = int(level + (0.5 if (x + y) % 2 else 0))
                px[x, y] = (*RAMP[max(0, min(level, 3))], 235)
        rng = random.Random(7 + t * 13)
        for _ in range(9):
            bolt(rng, px, BODY_W, BODY_H, rng.uniform(0, BODY_W), rng.uniform(0, BODY_H),
                 rng.uniform(-math.pi, math.pi), rng.randint(20, 48))
        frames.append(img)
    return frames


def surface_line(rng):
    """물결 대신 지지직 꺾이는 윗면 선. 양 끝이 이어진다."""
    xs = [0]
    while xs[-1] < SURF_W - 8:
        xs.append(xs[-1] + rng.randint(5, 12))
    ys = [rng.randint(-3, 3) for _ in xs]
    xs.append(SURF_W)
    ys.append(ys[0])
    line = []
    for x in range(SURF_W):
        i = max(i for i, cx in enumerate(xs) if cx <= x)
        k = (x - xs[i]) / (xs[i + 1] - xs[i])
        line.append(SURF_LINE + round(ys[i] + (ys[i + 1] - ys[i]) * k))
    return line


def surface_frames():
    frames = []
    for t in range(FRAMES):
        img = Image.new('RGBA', (SURF_W, SURF_H))
        px = img.load()
        rng = random.Random(100 + t * 7)
        line = surface_line(rng)
        for x in range(SURF_W):
            top = line[x]
            for y in range(top, SURF_H):
                d = y - top
                if d == 0:
                    c, a = RAMP[7], 255
                elif d <= 2:
                    c, a = RAMP[6], 255
                elif d <= 5:
                    c, a = RAMP[5], 250
                elif d <= 11:
                    c, a = RAMP[4] if (x + y) % 2 else RAMP[5], 245
                else:
                    # 아래로 갈수록 몸통 색으로 옅어진다.
                    k = (d - 11) / (SURF_H - top - 11)
                    c, a = RAMP[3] if (x + y) % 3 else RAMP[4], int(240 * (1 - k))
                px[x, y] = (*c, a)
            px[x, top - 1] = (*RAMP[5], 170)
        # 윗면에서 위로 튀는 잔 번개
        for _ in range(8):
            x0 = rng.randrange(SURF_W)
            bolt(rng, px, SURF_W, SURF_H, x0, line[x0] - 1, -math.pi / 2 + rng.uniform(-0.5, 0.5), rng.randint(6, 12), wrap_y=False)
        frames.append(img)
    return frames


def strip(frames):
    w, h = frames[0].size
    out = Image.new('RGBA', (w * len(frames), h))
    for i, f in enumerate(frames):
        out.paste(f, (i * w, 0))
    return out


def glow():
    h = 40
    img = Image.new('RGBA', (1, h))
    for y in range(h):
        # 위로 갈수록 계단식으로 옅어진다.
        k = y / h
        img.putpixel((0, y), (*RAMP[5], int(120 * (int(k * 6) / 6))))
    return img


def main():
    strip(body_frames()).save(os.path.join(OUT, 'rift_electric_body.png'))
    strip(surface_frames()).save(os.path.join(OUT, 'rift_electric_surface.png'))
    glow().save(os.path.join(OUT, 'rift_electric_glow.png'))


if __name__ == '__main__':
    main()

"""사용자가 준 구미호 원화(스테이지 2 보스)를 다시 그리지 않고 부위별로 움직여 떠 있기 스트립을 만든다.

실행: python tools/make_fox_boss_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

tools/monster_src/fox_boss/concept.png 는 초록 배경 원화(1376x768)다.
- 몸과 꼬리는 한 덩어리다. 꼬리와 흩날리는 머리카락만 뿌리에서 끝으로 갈수록 크게 물결치게 격자로 비튼다.
- 방울은 손잡이 아래를 떼어 손을 축으로 흔든다.
- 떨어져 떠 있는 부적 4장과 보라 소용돌이 3개(주변 불티 포함)는 따로 떼어 부적은 팔랑이고 소용돌이는 돈다.
게임에서는 1배로 그린다. 꼬리가 뒤로 길어서 몸이 프레임 가운데에 오도록 왼쪽을 비워 둔다.
"""
import math
import os

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TOOLS, 'monster_src', 'fox_boss', 'concept.png')
OUT = os.path.join(TOOLS, '..', 'assets', 'monster')

FRAMES = 8
SCALE = 0.34
# 원화에서 몸통(판정 상자) 가운데의 x. 게임의 boss.x가 이 세로줄이다.
BODY_X = 335
PAD = 60
BELL_BOX = (100, 203, 172, 292)
BELL_PIVOT = (153, 199)
TAIL_ROOT_X = 600
WAVE_AMP = 10
BOB = 5


def key_green(img):
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if g > 150 and g > r + 60 and g > b + 60:
                px[x, y] = (0, 0, 0, 0)
            elif g > r + 25 and g > b + 25:
                px[x, y] = (r, min(g, max(r, b)), b, a)


def components(img):
    w, h = img.size
    px = img.load()
    seen = bytearray(w * h)
    comps = []
    for y0 in range(h):
        for x0 in range(w):
            if seen[y0 * w + x0] or not px[x0, y0][3]:
                continue
            stack = [(x0, y0)]
            seen[y0 * w + x0] = 1
            comp = []
            while stack:
                x, y = stack.pop()
                comp.append((x, y))
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny * w + nx] and px[nx, ny][3]:
                        seen[ny * w + nx] = 1
                        stack.append((nx, ny))
            comps.append(comp)
    return sorted(comps, key=len, reverse=True)


def summary(comp, px):
    xs = [p[0] for p in comp]
    ys = [p[1] for p in comp]
    r = sum(px[p][0] for p in comp) / len(comp)
    b = sum(px[p][2] for p in comp) / len(comp)
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2), r, b


def split_parts(img):
    """(몸, 부적 목록, 소용돌이 목록)을 원화 크기 레이어로 나눈다. 레이어마다 (그림, 중심)이다."""
    px = img.load()
    comps = [c for c in components(img) if len(c) >= 15]
    body = [comps[0]]
    big = [(c, *summary(c, px)) for c in comps[1:] if len(c) > 1000]
    talismans = [[c] for c, _, r, b in big if r > b]
    orbs = [[c] for c, _, r, b in big if b > r]
    centers = {id(g): summary(g[0], px)[0] for g in talismans + orbs}
    # 불티와 연기 조각은 색이 같은 가장 가까운 부적이나 소용돌이에 붙여 함께 움직인다.
    for c in comps[1:]:
        if len(c) > 1000:
            continue
        center, r, b = summary(c, px)
        groups = talismans if r > b + 20 else orbs if b > r + 10 else []
        near = min(groups, key=lambda g: math.dist(center, centers[id(g)]), default=None)
        if near is not None and math.dist(center, centers[id(near)]) < 140:
            near.append(c)
        else:
            body.append(c)

    def layer(group):
        out = Image.new('RGBA', img.size)
        op = out.load()
        for c in group:
            for p in c:
                op[p] = px[p]
        return out
    return layer(body), [(layer(g), centers[id(g)]) for g in talismans], [(layer(g), centers[id(g)]) for g in orbs]


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def wave_weight(x, y):
    tail = smooth((x - TAIL_ROOT_X) / 260)
    hair = smooth((x - 390) / 180) * (1 - smooth((y - 250) / 60)) * (1 - smooth((120 - y) / 40))
    return max(tail, 0.8 * hair)


def warp(img, phase):
    w, h = img.size
    step = 16

    def source(x, y):
        weight = wave_weight(x, y)
        a = phase - (x - TAIL_ROOT_X) / 90
        return x - WAVE_AMP * 0.35 * weight * math.cos(a), y - WAVE_AMP * weight * math.sin(a)
    mesh = []
    for y in range(0, h, step):
        for x in range(0, w, step):
            x1, y1 = min(x + step, w), min(y + step, h)
            mesh.append(((x, y, x1, y1), source(x, y) + source(x, y1) + source(x1, y1) + source(x1, y)))
    return img.transform((w, h), Image.MESH, mesh, Image.BICUBIC)


def float_frame(body, bell, talismans, orbs, phase):
    w, h = body.size
    canvas = Image.new('RGBA', (w + 2 * PAD, h + 2 * PAD))
    bob = round(BOB * math.sin(phase))
    for orb, center in orbs:
        spun = orb.rotate(-math.degrees(phase) * 2, Image.BICUBIC, center=center)
        canvas.alpha_composite(spun, (PAD, PAD + bob + round(3 * math.sin(phase + center[0] / 200))))
    canvas.alpha_composite(warp(body, phase), (PAD, PAD + bob))
    canvas.alpha_composite(bell.rotate(5 * math.sin(phase + 1), Image.BICUBIC, center=BELL_PIVOT), (PAD, PAD + bob))
    for i, (talisman, center) in enumerate(talismans):
        flutter = talisman.rotate(4 * math.sin(phase * 2 + i), Image.BICUBIC, center=center)
        canvas.alpha_composite(flutter, (PAD, PAD + bob + round(6 * math.sin(phase + i * 1.7))))
    return canvas


def tint_white(img):
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            if px[x, y][3]:
                px[x, y] = (255, 255, 255, px[x, y][3])
    return out


def main():
    img = Image.open(SRC).convert('RGBA')
    key_green(img)
    body, talismans, orbs = split_parts(img)
    bell = Image.new('RGBA', body.size)
    bell.paste(body.crop(BELL_BOX), BELL_BOX[:2])
    body.paste((0, 0, 0, 0), BELL_BOX)
    frames = [float_frame(body, bell, talismans, orbs, 2 * math.pi * i / FRAMES) for i in range(FRAMES)]
    box = frames[0].getbbox()
    for f in frames[1:]:
        b = f.getbbox()
        box = (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    small = []
    for f in frames:
        f = f.crop(box).convert('RGBa')
        small.append(f.resize((round(f.width * SCALE), round(f.height * SCALE)), Image.LANCZOS).convert('RGBA'))
    fw, fh = small[0].size
    body_x = round((BODY_X + PAD - box[0]) * SCALE)
    frame_w = 2 * max(body_x, fw - body_x)
    left = frame_w // 2 - body_x
    sheet = Image.new('RGBA', (frame_w * FRAMES, fh))
    for i, f in enumerate(small):
        sheet.alpha_composite(f, (i * frame_w + left, 0))
    sheet.save(os.path.join(OUT, 'witch_float.png'))
    tint_white(sheet).save(os.path.join(OUT, 'witch_float_flash.png'))
    print('frame', frame_w, fh)


if __name__ == '__main__':
    main()

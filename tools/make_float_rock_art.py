"""스테이지 2 발판 등반, 자동 등반, 보스방에 놓는 '중력으로 떠다니는 돌' 발판을 만든다.

실행: python tools/make_float_rock_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

tools/map_src/stage2/rocks/ 의 원본은 PixelLab create_image_pro 결과 그대로다. 스테이지 2 근경(map_src/stage2/near.png)의 떠 있는 바위를
스타일로 넣었고, 위는 평평한 석판, 아래는 뾰족하게 좁아지는 바위 덩어리다.
- a_0~3: 128x64 (폭 73~99), b_0~3: 160x64 (폭 145~149), c_0~8: 88x52 (폭 44~48, 쓰지 않음)

발판 폭은 config의 등반 단계마다 다르다. 원본 폭이 가장 가까운 바위 둘을 골라, 이웃과 가장 닮은 세로줄을 빼거나 겹쳐 넣어
원본 픽셀 5칸 단위의 폭으로 맞춘다. 게임은 폭이 가장 가까운 것을 골라 2배로 그린다.
바위 밑에 떠 있던 작은 자갈은 떼어 내 따로 저장한다. 게임이 위아래로 흔들며 그려 떠다니는 느낌을 준다.
"""
import json
import os

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TOOLS, 'map_src', 'stage2', 'rocks')
OUT = os.path.join(TOOLS, '..', 'assets', 'map')
BASES = ('a_2', 'a_0', 'a_3', 'a_1', 'b_1', 'b_3', 'b_0', 'b_2')
# 원본 픽셀 단위 폭. 게임에서는 2배(120~270px)로 그린다.
WIDTHS = range(60, 136, 5)
VARIANTS = 2
# 이보다 작은 떨어진 덩어리는 자갈로 떼어 낸다.
PEBBLE_MAX = 40
# 줄을 빼거나 넣을 때 양 끝에서 이만큼은 건드리지 않는다.
EDGE_KEEP = 6
# 한 번 고친 자리 주변은 이 폭만큼 다시 고르지 않아 고친 자리가 한곳에 몰리지 않게 한다.
SPREAD = 5
SHEET_W = 1024
# 아랫부분 끝에 까는 보랏빛 중력 빛(원본 픽셀)
GLOW_SIZE = (56, 20)
GLOW_COLOR = (170, 110, 255)


def components(img):
    """알파가 있는 픽셀을 8방향으로 이은 덩어리들."""
    px = img.load()
    w, h = img.size
    seen = set()
    blobs = []
    for sy in range(h):
        for sx in range(w):
            if not px[sx, sy][3] or (sx, sy) in seen:
                continue
            blob, stack = [], [(sx, sy)]
            seen.add((sx, sy))
            while stack:
                x, y = stack.pop()
                blob.append((x, y))
                for nx in (x - 1, x, x + 1):
                    for ny in (y - 1, y, y + 1):
                        if 0 <= nx < w and 0 <= ny < h and px[nx, ny][3] and (nx, ny) not in seen:
                            seen.add((nx, ny))
                            stack.append((nx, ny))
            blobs.append(blob)
    return blobs


def split_pebbles(img):
    """바위 몸통과 떨어진 작은 자갈들을 나눈다. 자갈은 (그림, 몸통 왼쪽 위 기준 위치)로 돌려준다."""
    body = img.copy()
    px = body.load()
    pebbles = []
    for blob in components(img):
        if len(blob) >= PEBBLE_MAX:
            continue
        xs = [x for x, _ in blob]
        ys = [y for _, y in blob]
        box = (min(xs), min(ys), max(xs) + 1, max(ys) + 1)
        piece = Image.new('RGBA', (box[2] - box[0], box[3] - box[1]))
        for x, y in blob:
            piece.putpixel((x - box[0], y - box[1]), px[x, y])
            px[x, y] = (0, 0, 0, 0)
        if len(blob) >= 4:
            pebbles.append((piece, box[0], box[1]))
    bbox = body.getbbox()
    body = body.crop(bbox)
    return body, [(piece, x - bbox[0], y - bbox[1]) for piece, x, y in pebbles]


def column_cost(cols, i, j):
    cost = 0
    for a, b in zip(cols[i], cols[j]):
        # 한쪽만 투명한 칸은 모양이 바뀌므로 크게 친다.
        if (a[3] > 0) != (b[3] > 0):
            cost += 600
        elif a[3]:
            cost += abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])
    return cost


def fit_width(img, target):
    px = img.load()
    cols = [[px[x, y] for y in range(img.height)] for x in range(img.width)]
    touched = []
    while len(cols) != target:
        grow = len(cols) < target
        best, best_i = None, None
        for i in range(EDGE_KEEP, len(cols) - EDGE_KEEP):
            if any(abs(i - t) < SPREAD for t in touched):
                continue
            cost = column_cost(cols, i, i + 1) if grow else column_cost(cols, i - 1, i) + column_cost(cols, i, i + 1)
            if best is None or cost < best:
                best, best_i = cost, i
        if best_i is None:
            touched = []
            continue
        if grow:
            cols.insert(best_i + 1, list(cols[best_i]))
            touched = [t + 1 if t > best_i else t for t in touched] + [best_i, best_i + 1]
        else:
            del cols[best_i]
            touched = [t - 1 if t > best_i else t for t in touched] + [best_i]
    out = Image.new('RGBA', (len(cols), img.height))
    out.putdata([cols[x][y] for y in range(img.height) for x in range(len(cols))])
    return out


def glow():
    w, h = GLOW_SIZE
    img = Image.new('RGBA', (w, h))
    px = img.load()
    for y in range(h):
        for x in range(w):
            d = ((x + 0.5 - w / 2) / (w / 2)) ** 2 + ((y + 0.5 - h / 2) / (h / 2)) ** 2
            if d < 1:
                # 계단식으로 옅어지게 해 픽셀 그림과 어울리게 한다.
                level = int((1 - d) * 4) / 4
                px[x, y] = (*GLOW_COLOR, int(150 * level))
    return img


def main():
    bases = []
    pebbles = []
    for name in BASES:
        body, found = split_pebbles(Image.open(os.path.join(SRC, name + '.png')).convert('RGBA'))
        bases.append(body)
        pebbles += [piece for piece, _, _ in found]
    pieces = []
    for width in WIDTHS:
        nearest = sorted(bases, key=lambda b: abs(b.width - width))[:VARIANTS]
        for body in nearest:
            pieces.append((width, fit_width(body, width)))
    pebbles = sorted(pebbles, key=lambda p: p.width * p.height)[-6:]
    items = [img for _, img in pieces] + pebbles + [glow()]
    # 줄 단위로 늘어놓는다.
    x = y = row_h = 0
    rects = []
    for img in items:
        if x + img.width > SHEET_W:
            x, y = 0, y + row_h + 1
            row_h = 0
        rects.append((x, y, img.width, img.height))
        x += img.width + 1
        row_h = max(row_h, img.height)
    sheet = Image.new('RGBA', (SHEET_W, y + row_h))
    for img, (rx, ry, _, _) in zip(items, rects):
        sheet.paste(img, (rx, ry))
    sheet.save(os.path.join(OUT, 'float_rocks.png'))
    rocks = [{'w': w, 'rect': rect} for (w, _), rect in zip(pieces, rects)]
    data = {'rocks': rocks, 'pebbles': rects[len(pieces):len(pieces) + len(pebbles)], 'glow': rects[-1]}
    with open(os.path.join(OUT, 'float_rocks.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1)
    print(len(rocks), 'rocks', len(pebbles), 'pebbles', sheet.size)


if __name__ == '__main__':
    main()

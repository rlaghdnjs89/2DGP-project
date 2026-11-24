"""투명 배경 디자인을 목표 너비로 줄여 픽셀아트로 만든다.
원본 픽셀을 팔레트 이미지(B 시안)의 가장 가까운 색으로 바꾼 뒤, 블록마다 가장 많은 색(최빈값)을 고른다."""
import sys
from collections import Counter
from PIL import Image

EXTRA = [(150, 200, 225), (220, 240, 250)]  # 안경 렌즈 반사색


def palette_of(path):
    im = Image.open(path).convert('RGBA')
    cols = {c[1][:3] for c in im.getcolors(1 << 16) if c[1][3] > 0}
    return sorted(cols) + EXTRA


def nearest(c, pal, cache):
    if c not in cache:
        cache[c] = min(pal, key=lambda q: (q[0] - c[0]) ** 2 * 3 + (q[1] - c[1]) ** 2 * 4 + (q[2] - c[2]) ** 2 * 2)
    return cache[c]


def mode_downscale(im, tw, pal):
    s = im.width / tw
    th = round(im.height / s)
    q = im.convert('RGBA')
    a = q.load()
    cache = {}
    out = Image.new('RGBA', (tw, th))
    o = out.load()
    for ty in range(th):
        for tx in range(tw):
            x0, x1 = int(tx * s), max(int(tx * s) + 1, int((tx + 1) * s))
            y0, y1 = int(ty * s), max(int(ty * s) + 1, int((ty + 1) * s))
            cnt, opaque, total = Counter(), 0, 0
            for y in range(y0, min(y1, q.height)):
                for x in range(x0, min(x1, q.width)):
                    total += 1
                    r, g, b, al = a[x, y]
                    if al > 128:
                        opaque += 1
                        cnt[nearest((r >> 2 << 2, g >> 2 << 2, b >> 2 << 2), pal, cache)] += 1
            if total and opaque * 2 >= total:
                o[tx, ty] = cnt.most_common(1)[0][0] + (255,)
    return out


if __name__ == '__main__':
    src, dst, tw, palsrc = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    out = mode_downscale(Image.open(src), tw, palette_of(palsrc))
    print(out.size)
    out.save(dst)

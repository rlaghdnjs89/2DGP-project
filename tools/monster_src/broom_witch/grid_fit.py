"""원본 이미지(user_design.png)의 픽셀 격자 크기와 시작 위치를 찾는다. 색이 바뀌는 경계가 격자선에 가장 많이 걸리는 값을 고른다."""
import sys
from PIL import Image


def edge_profiles(im):
    g = im.convert('L')
    p = g.load()
    w, h = g.size
    ex = [0.0] * w
    ey = [0.0] * h
    for y in range(1, h):
        for x in range(1, w):
            v = p[x, y]
            ex[x] += abs(v - p[x - 1, y])
            ey[y] += abs(v - p[x, y - 1])
    return ex, ey


def fit(e, lo=6.5, hi=8.5):
    n = len(e)
    mean = sum(e) / n
    best = None
    P = lo
    while P <= hi:
        ph = 0.0
        while ph < P:
            k, s, c = 0, 0.0, 0
            while True:
                x = int(round(ph + k * P))
                if x >= n:
                    break
                s += e[x]
                c += 1
                k += 1
            score = s / c / mean
            if best is None or score > best[0]:
                best = (score, P, ph)
            ph += 0.25
        P += 0.01
    return best


if __name__ == '__main__':
    im = Image.open(sys.argv[1])
    ex, ey = edge_profiles(im)
    print('x', fit(ex))
    print('y', fit(ey))

"""사용자가 준 초록 배경 디자인(user_design.png)을 투명 배경으로 바꾸고, 떨어진 파편(빨간 종이, 보라 가루, 워터마크)을 지운다."""
import sys
from collections import deque
from PIL import Image


def key(src):
    im = Image.open(src).convert('RGBA')
    p = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = p[x, y]
            if g > 120 and g > r + 50 and g > b + 50:
                p[x, y] = (0, 0, 0, 0)
            elif g > max(r, b) + 10:  # 초록 번짐 제거
                p[x, y] = (r, max(r, b), b, a)
    return im


def keep_big(im, min_size):
    p = im.load()
    w, h = im.size
    seen = [[False] * w for _ in range(h)]
    comps = []
    for y in range(h):
        for x in range(w):
            if p[x, y][3] and not seen[y][x]:
                q, pts = deque([(x, y)]), []
                seen[y][x] = True
                while q:
                    cx, cy = q.popleft()
                    pts.append((cx, cy))
                    for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx] and p[nx, ny][3]:
                            seen[ny][nx] = True
                            q.append((nx, ny))
                comps.append(pts)
    comps.sort(key=len, reverse=True)
    for c in comps:
        if len(c) < min_size:
            for xy in c:
                p[xy] = (0, 0, 0, 0)
    return [len(c) for c in comps[:6]]


if __name__ == '__main__':
    im = key(sys.argv[1])
    print(keep_big(im, int(sys.argv[3])))
    im = im.crop(im.getbbox())
    print(im.size)
    im.save(sys.argv[2])

"""두 후보를 4배 확대해 회색 배경에 나란히 놓은 비교 이미지를 만든다. B는 검은 배경을 가장자리에서 flood fill로 지운다."""
from collections import deque
from PIL import Image


def clear_edge_black(im, tol=8):
    im = im.convert('RGBA')
    p = im.load()
    w, h = im.size
    q = deque([(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)])
    seen = set()
    while q:
        x, y = q.popleft()
        if (x, y) in seen or not (0 <= x < w and 0 <= y < h):
            continue
        seen.add((x, y))
        r, g, b, a = p[x, y]
        if a and max(r, g, b) <= tol:
            p[x, y] = (0, 0, 0, 0)
            q.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    return im


a = Image.open('design_a_proflash.png').convert('RGBA')
b = clear_edge_black(Image.open('design_b_img2px.png'))
b.save('design_b_img2px_keyed.png')
S = 4
W = a.width * S + b.width * S + 60
H = max(a.height, b.height) * S + 40
out = Image.new('RGBA', (W, H), (92, 96, 104, 255))
out.alpha_composite(a.resize((a.width * S, a.height * S), Image.NEAREST), (20, 20))
out.alpha_composite(b.resize((b.width * S, b.height * S), Image.NEAREST), (40 + a.width * S, 20))
out.save('compare_ab.png')

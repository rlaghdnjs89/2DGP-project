"""원본(user_design.png)을 찾아낸 픽셀 격자(크기 7.68, 시작 x 5.25 / y 6.25)대로 각 칸 중앙의 색을 뽑아 원래 해상도 픽셀아트로 되돌린다."""
import sys
from collections import Counter
from PIL import Image
from key_user import key, keep_big

P, PX, PY = 7.68, 5.25, 6.25


def sample(im):
    p = im.load()
    w, h = im.size
    cols = int((w - PX) / P)
    rows = int((h - PY) / P)
    out = Image.new('RGBA', (cols, rows))
    o = out.load()
    for j in range(rows):
        for i in range(cols):
            cx, cy = PX + (i + 0.5) * P, PY + (j + 0.5) * P
            pts = [p[int(cx) + dx, int(cy) + dy] for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2)
                   if 0 <= int(cx) + dx < w and 0 <= int(cy) + dy < h]
            opaque = [q for q in pts if q[3] > 128]
            if len(opaque) * 2 < len(pts):
                continue
            # 칸 안의 잡음을 줄이려고 채널별 중앙값을 쓴다
            r, g, b = (sorted(q[k] for q in opaque)[len(opaque) // 2] for k in range(3))
            o[i, j] = (r, min(g, max(r, b)), b, 255)  # 초록 번짐 제거
    return out


def reduce_colors(im, dist):
    """JPEG 잡음으로 늘어난 색을 정리한다. 많이 쓰인 색부터 대표색으로 두고, 거리 dist 안의 색은 그 대표색으로 합친다.
    눈동자 파랑처럼 적게 쓰였지만 동떨어진 색은 따로 남는다."""
    p = im.load()
    counts = sorted(((c, rgba[:3]) for c, rgba in im.getcolors(1 << 16) if rgba[3]), reverse=True)
    reps, remap = [], {}
    for _, c in counts:
        for r in reps:
            if sum((a - b) ** 2 for a, b in zip(c, r)) <= dist * dist:
                remap[c] = r
                break
        else:
            reps.append(c)
            remap[c] = c
    for y in range(im.height):
        for x in range(im.width):
            q = p[x, y]
            if q[3]:
                p[x, y] = remap[q[:3]] + (255,)
    return im


if __name__ == '__main__':
    im = key(sys.argv[1])
    keep_big(im, 3000)
    out = sample(im)
    out = out.crop(out.getbbox())
    out = reduce_colors(out, int(sys.argv[3]) if len(sys.argv) > 3 else 14)
    # 얼굴 왼쪽 윤곽에 초록 배경이 섞여 회녹색이 된 픽셀을 윤곽선 색으로 바꾼다
    for xy in ((34, 20), (35, 22), (37, 25), (38, 26)):
        out.putpixel(xy, (0x15, 0x17, 0x2b, 255))
    print(out.size, len(out.getcolors(1 << 16)))
    out.save(sys.argv[2])

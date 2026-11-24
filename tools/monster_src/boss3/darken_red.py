"""빨간 계열 픽셀만 검붉게(명도↓, 크림슨 쪽으로) 바꾼다. 검정/회색 갑옷·연기는 그대로 둔다.
사용: python darken_red.py in.png out.png [명도배율]"""
import colorsys
import sys
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
k = float(sys.argv[3]) if len(sys.argv) > 3 else 0.62
im = Image.open(src).convert('RGBA')
p = im.load()
for y in range(im.height):
    for x in range(im.width):
        r, g, b, a = p[x, y]
        if not a:
            continue
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if s < 0.35 or not (h > 0.88 or h < 0.06):
            continue
        # 채도가 높을수록 강하게 적용 (갑옷의 탁한 붉은 기는 약하게)
        t = min(1.0, (s - 0.35) / 0.35)
        nv = v * (1 - t * (1 - k))
        nh = 0.975 if t > 0.5 else h          # 살짝 크림슨 쪽 색상
        ns = min(1.0, s * (1 + 0.1 * t))
        rr, gg, bb = colorsys.hsv_to_rgb(nh, ns, nv)
        p[x, y] = (round(rr * 255), round(gg * 255), round(bb * 255), a)
im.save(dst)

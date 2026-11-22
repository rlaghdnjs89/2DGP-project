"""스테이지 1 후반의 비 연출 그림을 만든다.

- assets/bg/phase1_far_rain.png, phase1_near_rain.png: 원래 배경을 흐리게 하고 어둡고 푸른 빗안개 톤으로 바꾼 것.
  게임은 원래 배경 위에 이것을 서서히 겹쳐 그린다.
- assets/bg/rain_far.png, rain_near.png: 빗줄기 한 가닥. 바람에 밀려 위가 오른쪽으로 기운다.
- assets/bg/rain_splash.png: 땅에 떨어진 빗방울이 튀는 3프레임 스트립.

python tools/make_rain_art.py
"""
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
BG = ROOT / 'assets' / 'bg'

FOG = (84, 94, 108)
TINT = (0.80, 0.86, 0.98)
DARKEN = 0.82
SATURATION = 0.5


def blur_tiled(image, radius):
    """좌우로 이어 붙는 그림이므로 세 장을 이어 흐린 뒤 가운데를 잘라 이음매를 지킨다."""
    w, h = image.size
    wide = Image.new('RGBA', (w * 3, h))
    for i in range(3):
        wide.paste(image, (w * i, 0))
    return wide.filter(ImageFilter.GaussianBlur(radius)).crop((w, 0, 2 * w, h))


def rain_tone(path, out, radius, fog):
    src = Image.open(path).convert('RGBA')
    r, g, b, a = src.split()
    # 투명한 하늘의 검은 색이 번지지 않게 알파를 곱한 채로 흐린다.
    premul = Image.merge('RGBA', [ImageChops.multiply(c, a) for c in (r, g, b)] + [a])
    blurred = blur_tiled(premul, radius)
    result = []
    for (pr, pg, pb, ba), oa in zip(blurred.getdata(), a.getdata()):
        if ba == 0:
            color = (0, 0, 0)
        else:
            color = [c * 255 / ba for c in (pr, pg, pb)]
            gray = sum(color) / 3
            color = [gray + (c - gray) * SATURATION for c in color]
            color = [c * t * DARKEN for c, t in zip(color, TINT)]
            color = [c + (f - c) * fog for c, f in zip(color, FOG)]
        # 원래 그림 위에 다 겹쳤을 때 날카로운 테두리가 비치지 않도록 알파는 원본보다 작아지지 않게 한다.
        result.append(tuple(min(255, round(c)) for c in color) + (max(ba, oa),))
    image = Image.new('RGBA', src.size)
    image.putdata(result)
    image.save(out)


def streak(out, w, h, color):
    image = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    for y in range(h):
        # 위쪽(작은 y)이 오른쪽에 오도록 기울인다.
        x = round((w - 1) * (1 - y / (h - 1)))
        image.putpixel((x, y), color)
    image.save(out)


def splash(out):
    frame_w, h = 8, 4
    c = (190, 202, 220, 255)
    frames = (
        ((3, 3), (4, 3), (3, 2), (4, 2)),
        ((2, 2), (5, 2), (1, 1), (6, 1), (3, 3), (4, 3)),
        ((0, 0), (7, 0), (1, 2), (6, 2)),
    )
    image = Image.new('RGBA', (frame_w * len(frames), h), (0, 0, 0, 0))
    for i, pixels in enumerate(frames):
        for x, y in pixels:
            image.putpixel((i * frame_w + x, y), c)
    image.save(out)


def main():
    rain_tone(BG / 'phase1_far.png', BG / 'phase1_far_rain.png', 3, 0.35)
    rain_tone(BG / 'phase1_near.png', BG / 'phase1_near_rain.png', 2, 0.2)
    streak(BG / 'rain_far.png', 2, 7, (150, 162, 180, 255))
    streak(BG / 'rain_near.png', 4, 13, (200, 212, 230, 255))
    splash(BG / 'rain_splash.png')


if __name__ == '__main__':
    main()

"""추억의 차원(memories.py)에 쓰는 작은 그림을 코드로 그린다.

monster/firefly.png: 여름 차원의 반딧불. 가운데 흰 점, 연두 빛, 바깥 은은한 빛이 숨 쉬듯 커졌다 작아지는 8프레임.
monster/bullet_snow.png: 겨울 차원의 눈보라 정령이 던지는 눈덩이. 반짝이는 점이 둘레를 도는 4프레임(16px, 탄과 같은 크기).
fx/dimension-<계절>.png 손질: tools/render_dimension_fx.mjs로 날씨 효과를 렌더링한 뒤 이 스크립트를 돌린다.
  날씨 효과에는 아래로 갈수록 짙어지는 어두운 밤 장막이 깔려 있는데, 바닥에 맞춰 올려 그리면 화면 아래 띠만 장막이 없어
  계절 그림의 바닥 색이 위아래로 갈라져 보인다. 그래서 장막을 지우고 꽃잎, 반딧불, 낙엽, 눈만 남긴다.
  봄은 바닥에 쌓이는 진분홍 꽃잎 더미가 계절 그림의 연분홍 꽃잎 융단과 어울리지 않아 그 줄들도 지운다.

    node tools/render_dimension_fx.mjs && python tools/make_dimension_art.py
"""
import json
import math
import os

from PIL import Image

ASSETS = os.path.join(os.path.dirname(__file__), '..', 'assets')

FIREFLY_SIZE = 24
FIREFLY_FRAMES = 8
FIREFLY_CORE = (255, 255, 228)
FIREFLY_INNER = (226, 255, 132)
FIREFLY_OUTER = (170, 250, 70)

SNOW_SIZE = 16
SNOW_FRAMES = 4
SNOW_OUTLINE = (88, 118, 160)
SNOW_SHADE = (184, 212, 238)
SNOW_BODY = (240, 248, 255)
SNOW_SPARKLE = (255, 255, 255)

WEATHER = ('dimension-spring', 'dimension-summer', 'dimension-autumn', 'dimension-winter')
# 장막은 반투명하고 거의 검다. 반딧불의 은은한 빛무리도 이보다 밝다.
VEIL_ALPHA = 200
VEIL_BRIGHTNESS = 48
# 봄 날씨 효과(320x180)에서 꽃잎이 쌓이는 줄. 이 줄부터 아래를 지운다.
SPRING_LITTER_ROW = 168


def firefly():
    strip = Image.new('RGBA', (FIREFLY_SIZE * FIREFLY_FRAMES, FIREFLY_SIZE))
    center = (FIREFLY_SIZE - 1) / 2
    for frame in range(FIREFLY_FRAMES):
        pulse = 0.5 + 0.5 * math.sin(frame / FIREFLY_FRAMES * 2 * math.pi)
        outer = 8 + 3 * pulse
        for y in range(FIREFLY_SIZE):
            for x in range(FIREFLY_SIZE):
                d = math.hypot(x - center, y - center)
                if d <= 1.6:
                    color = FIREFLY_CORE + (255,)
                elif d <= 3.6:
                    color = FIREFLY_INNER + (230,)
                elif d <= outer:
                    # 픽셀 그림에 맞게 빛을 세 단계로 끊는다.
                    k = 1 - (d - 3.6) / (outer - 3.6)
                    color = FIREFLY_OUTER + ((40, 80, 120)[min(2, int(k * 3))],)
                else:
                    continue
                strip.putpixel((frame * FIREFLY_SIZE + x, y), color)
    strip.save(os.path.join(ASSETS, 'monster', 'firefly.png'))


def snowball():
    strip = Image.new('RGBA', (SNOW_SIZE * SNOW_FRAMES, SNOW_SIZE))
    center = (SNOW_SIZE - 1) / 2
    for frame in range(SNOW_FRAMES):
        for y in range(SNOW_SIZE):
            for x in range(SNOW_SIZE):
                d = math.hypot(x - center, y - center)
                if d > 6:
                    continue
                if d > 5:
                    color = SNOW_OUTLINE
                elif (x - center) + (y - center) > 3:
                    # 오른쪽 아래가 그늘진다.
                    color = SNOW_SHADE
                else:
                    color = SNOW_BODY
                strip.putpixel((frame * SNOW_SIZE + x, y), color + (255,))
        angle = frame / SNOW_FRAMES * 2 * math.pi
        sx = round(center + 3.5 * math.cos(angle))
        sy = round(center - 3.5 * math.sin(angle))
        strip.putpixel((frame * SNOW_SIZE + sx, sy), SNOW_SPARKLE + (255,))
    strip.save(os.path.join(ASSETS, 'monster', 'bullet_snow.png'))


def clean_weather():
    for name in WEATHER:
        path = os.path.join(ASSETS, 'fx', f'{name}.png')
        sheet = Image.open(path).convert('RGBA')
        with open(os.path.join(ASSETS, 'fx', f'{name}.json'), encoding='utf-8') as f:
            frames = [frame['frame'] for frame in json.load(f)['frames']]
        px = sheet.load()
        for r in frames:
            for y in range(r['h']):
                for x in range(r['w']):
                    cr, cg, cb, ca = px[r['x'] + x, r['y'] + y]
                    litter = name == 'dimension-spring' and y >= SPRING_LITTER_ROW
                    if litter or (ca < VEIL_ALPHA and max(cr, cg, cb) < VEIL_BRIGHTNESS):
                        px[r['x'] + x, r['y'] + y] = (0, 0, 0, 0)
        sheet.save(path)


if __name__ == '__main__':
    firefly()
    snowball()
    clean_weather()

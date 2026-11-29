"""스테이지 3 기믹(abyss.py)에 쓰는 그림을 코드로 그린다.

monster/abyss_wall.png: 심연의 눈 추격전에서 화면 왼쪽을 덮고 쫓아오는 검붉은 심연의 어둠. 오른쪽 가장자리가 물결치며 흐르는 4프레임(반 해상도로 그려 2배로 키움).
monster/abyss_wave.png: 어둠이 날리는 붉은 촉수 물결. 검귀의 참격(monster/lord_slash.png)을 스테이지 3 배경에 맞는 검붉은 크림슨으로 바꾸고 오른쪽으로 날아가게 뒤집음.
ui/rampage_vignette.png: 심연 폭주 동안 화면 가장자리에 번지는 주황빛.

    python tools/make_abyss_art.py
"""
import math
import os

from PIL import Image, ImageOps

ASSETS = os.path.join(os.path.dirname(__file__), '..', 'assets')

WALL_W = 180
WALL_H = 360
WALL_FRAMES = 4
WALL_COLOR = (12, 4, 6)
WALL_RIM = (196, 36, 48)

# 참격의 밝기를 스테이지 3 심연 배경에 맞는 검붉은 크림슨 계조로 옮긴다(어두운 쪽부터).
WAVE_RAMP = ((34, 6, 10), (92, 14, 22), (160, 26, 36), (224, 56, 56), (255, 134, 114), (255, 226, 212))

VIGNETTE_W = 160
VIGNETTE_H = 90
VIGNETTE_COLOR = (255, 96, 26)


def abyss_wall():
    strip = Image.new('RGBA', (WALL_W * WALL_FRAMES, WALL_H))
    for frame in range(WALL_FRAMES):
        phase = frame / WALL_FRAMES * 2 * math.pi
        for y in range(WALL_H):
            # 가장자리가 위아래로 흐르며 일렁인다.
            edge = WALL_W * (0.78 + 0.12 * math.sin(y / 19 + phase) + 0.05 * math.sin(y / 7 - 2 * phase))
            for x in range(WALL_W):
                gap = edge - x
                if gap < 0:
                    continue
                if gap < 2:
                    color, alpha = WALL_RIM, 150
                elif gap < 60:
                    # 가장자리에서 안쪽으로 갈수록 보랏빛이 짙은 어둠으로 가라앉는다.
                    k = (gap - 2) / 58
                    color = tuple(round(r + (d - r) * k) for r, d in zip(WALL_RIM, WALL_COLOR))
                    alpha = round(110 + 145 * k)
                else:
                    color, alpha = WALL_COLOR, 255
                strip.putpixel((frame * WALL_W + x, y), color + (alpha,))
    strip = strip.resize((strip.width * 2, strip.height * 2), Image.NEAREST)
    strip.save(os.path.join(ASSETS, 'monster', 'abyss_wall.png'))


def abyss_wave():
    slash = Image.open(os.path.join(ASSETS, 'monster', 'lord_slash.png')).convert('RGBA')
    gray = ImageOps.grayscale(slash)
    wave = Image.new('RGBA', slash.size)
    for y in range(slash.height):
        for x in range(slash.width):
            alpha = slash.getpixel((x, y))[3]
            if alpha == 0:
                continue
            level = gray.getpixel((x, y)) / 256
            wave.putpixel((x, y), WAVE_RAMP[int(level * len(WAVE_RAMP))] + (alpha,))
    # 검귀의 참격은 왼쪽으로 날아오고, 어둠의 물결은 뒤에서 오른쪽으로 날아간다. 프레임 순서는 그대로 두고 프레임마다 뒤집는다.
    frame_w = 160
    flipped = Image.new('RGBA', wave.size)
    for i in range(wave.width // frame_w):
        frame = wave.crop((i * frame_w, 0, (i + 1) * frame_w, wave.height))
        flipped.paste(ImageOps.mirror(frame), (i * frame_w, 0))
    flipped.save(os.path.join(ASSETS, 'monster', 'abyss_wave.png'))


def rampage_vignette():
    image = Image.new('RGBA', (VIGNETTE_W, VIGNETTE_H))
    for y in range(VIGNETTE_H):
        for x in range(VIGNETTE_W):
            d = math.hypot((x + 0.5) / VIGNETTE_W * 2 - 1, (y + 0.5) / VIGNETTE_H * 2 - 1) / math.sqrt(2)
            k = max(0, (d - 0.6) / 0.4)
            # 픽셀 그림처럼 네 단계로 끊고, 가운데는 비워 둔다.
            alpha = (0, 40, 80, 120, 160)[min(4, int(k * 5))]
            image.putpixel((x, y), VIGNETTE_COLOR + (alpha,))
    image.save(os.path.join(ASSETS, 'ui', 'rampage_vignette.png'))


if __name__ == '__main__':
    abyss_wall()
    abyss_wave()
    rampage_vignette()

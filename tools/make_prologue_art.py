"""프롤로그 그림을 게임용 스트립으로 만든다.

실행: python tools/make_prologue_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

tools/prologue_src/ 의 그림은 PixelLab으로 만들었다.
- bg.png: 최후의 결전 장소(심연 위 폐허 제단과 붉은 일식). create_image_pro 640x360.
- boss_<동작>.png: 그림자로 그린 최종보스. animate_image_pixminimax 결과(256px, 0번은 입력 프레임)를 이어 붙였다.
- hero_<동작>.png: 스테이지 3 모습의 주인공. 192px 캔버스, 발이 바닥에서 8px 위에 있다.
"""
import os
from collections import deque

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TOOLS, 'prologue_src')
OUT = os.path.join(TOOLS, '..', 'assets', 'prologue')

# (저장 이름, 시트, 쓸 프레임). 보스가 휘두르는 프레임의 보랏빛 칼자국은 남긴다.
BOSS_STRIPS = (
    ('idle', 'idle', (0, 1, 2, 3, 4, 5, 6, 7)),
    ('walk', 'walk', (1, 2, 3, 4, 5, 6, 7, 8)),
    # 칼끝을 앞으로 내지른 채 달려드는 자세
    ('lunge', 'slash', (1,)),
    ('slash', 'slash', (3, 4, 5, 6, 7, 8)),
    ('block', 'block', (1, 2, 3, 4)),
    ('cast', 'cast', (1, 2, 3, 4, 5, 6, 7, 8)),
    ('laugh', 'laugh', (1, 2, 3, 4, 5, 6, 7, 8)),
)
BOSS_FRAME = 256
HERO_STRIPS = (
    # 함정에 맞아 휘청이다 무릎 꿇고 두 손으로 버틴다. 1번 머리 옆의 흰 줄은 떨어진 작은 덩어리라 지워진다.
    ('kneel', 'kneel', (1, 2, 3, 4, 5, 6, 7, 8)),
    # 버티던 팔이 꺾여 앞으로 엎어진다. 0-4번은 무릎 꿇은 자세와 거의 같아 뺀다.
    ('collapse', 'collapse', (5, 6, 7, 8)),
)
HERO_FRAME = 192
# 이보다 작은 떨어진 덩어리는 생성기가 덧그린 효과로 보고 지운다. kneel 1번 머리 옆의 흰 줄이 65px이다.
MIN_BLOB = 80
# 힘을 빼앗겨 그림자가 된 주인공의 색. 밝기 0-255를 이 사이로 옮긴다. 스테이지 1의 검은 몸과 같은 계열이다.
SHADOW_DARK = (8, 6, 12)
SHADOW_LIGHT = (62, 48, 78)
# 쓰러진 검은 몸이 어두운 바닥에 묻히지 않게 보스처럼 가장자리에 보랏빛 윤곽을 두른다.
SHADOW_RIM = (112, 72, 160)

# 화면 크기에 맞춰 배경을 이만큼 늘린다.
BG_SCALE = 2
# 대시 빛줄기의 두께 방향 불투명도. 255인 가운데 줄은 하얗게 칠한다.
STREAK_ALPHAS = (40, 110, 200, 255, 200, 110, 40)


def frames(sheet, size, picks):
    image = Image.open(os.path.join(SRC, f'{sheet}.png')).convert('RGBA')
    return [image.crop((i * size, 0, (i + 1) * size, size)) for i in picks]


def save_strip(name, images):
    w, h = images[0].size
    strip = Image.new('RGBA', (w * len(images), h), (0, 0, 0, 0))
    for i, image in enumerate(images):
        strip.alpha_composite(image, (i * w, 0))
    strip.save(os.path.join(OUT, f'{name}.png'))


def drop_blobs(image):
    px = image.load()
    w, h = image.size
    seen = set()
    for sy in range(h):
        for sx in range(w):
            if (sx, sy) in seen or px[sx, sy][3] == 0:
                continue
            blob = []
            queue = deque([(sx, sy)])
            seen.add((sx, sy))
            while queue:
                x, y = queue.popleft()
                blob.append((x, y))
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and px[nx, ny][3] > 0:
                        seen.add((nx, ny))
                        queue.append((nx, ny))
            if len(blob) < MIN_BLOB:
                for x, y in blob:
                    px[x, y] = (0, 0, 0, 0)
    return image


def shadow(image):
    out = image.copy()
    src = image.load()
    px = out.load()
    w, h = out.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = src[x, y]
            if not a:
                continue
            edge = any(not (0 <= nx < w and 0 <= ny < h) or src[nx, ny][3] == 0
                       for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
            if edge:
                px[x, y] = SHADOW_RIM + (a,)
            else:
                t = (0.3 * r + 0.59 * g + 0.11 * b) / 255
                px[x, y] = tuple(round(d + (l - d) * t) for d, l in zip(SHADOW_DARK, SHADOW_LIGHT)) + (a,)
    return out


def dot_image(name, size, rings):
    """가운데에서 거리마다 색을 정한 작은 점. rings는 (반지름, (r, g, b, a))를 안쪽부터 늘어놓는다."""
    image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    px = image.load()
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            d = ((x - c) ** 2 + (y - c) ** 2) ** 0.5
            for radius, color in rings:
                if d <= radius:
                    px[x, y] = color
                    break
    image.save(os.path.join(OUT, f'{name}.png'))


def streak_image(name, color):
    """대시 빛줄기. 길이 방향으로 늘려 그리므로 두께 방향으로만 가운데가 하얗게 밝고 가장자리가 옅어진다."""
    image = Image.new('RGBA', (4, len(STREAK_ALPHAS)), (0, 0, 0, 0))
    for y, alpha in enumerate(STREAK_ALPHAS):
        rgb = (255, 255, 255) if alpha == 255 else color
        for x in range(image.width):
            image.putpixel((x, y), rgb + (alpha,))
    image.save(os.path.join(OUT, f'{name}.png'))


def seal_image():
    """주인공 발밑에 열리는 함정 진. 옆에서 본 납작한 타원 두 겹과 룬 눈금이다."""
    w, h = 72, 14
    image = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    px = image.load()
    cx, cy = (w - 1) / 2, (h - 1) / 2
    for y in range(h):
        for x in range(w):
            d = ((x - cx) / (w / 2)) ** 2 + ((y - cy) / (h / 2)) ** 2
            inner = ((x - cx) / (w / 2 - 7)) ** 2 + ((y - cy) / (h / 2 - 2.5)) ** 2
            if 0.78 <= d <= 1:
                px[x, y] = (226, 196, 255, 255)
            elif 0.86 <= inner <= 1.12:
                px[x, y] = (168, 96, 255, 230)
            elif inner < 0.86 and (x // 3 + y) % 7 == 0:
                px[x, y] = (120, 60, 210, 200)
            elif d < 0.78:
                px[x, y] = (90, 40, 170, 90)
    image.save(os.path.join(OUT, 'seal.png'))


def main():
    os.makedirs(OUT, exist_ok=True)
    bg = Image.open(os.path.join(SRC, 'bg.png')).convert('RGB')
    bg.resize((bg.width * BG_SCALE, bg.height * BG_SCALE), Image.NEAREST).save(os.path.join(OUT, 'bg.png'))

    for name, sheet, picks in BOSS_STRIPS:
        save_strip(f'boss_{name}', frames(f'boss_{sheet}', BOSS_FRAME, picks))
    for name, sheet, picks in HERO_STRIPS:
        images = [drop_blobs(image) for image in frames(f'hero_{sheet}', HERO_FRAME, picks)]
        save_strip(f'hero_{name}', images)
        save_strip(f'hero_{name}_shadow', [shadow(image) for image in images])

    # 바람에 날리는 불티, 주인공에게서 빠져나가는 빛 알갱이, 보스가 흘리는 그림자 연기
    dot_image('ember', 3, ((0.6, (255, 214, 140, 255)), (1.6, (232, 72, 48, 200))))
    dot_image('mote', 5, ((0.8, (255, 252, 226, 255)), (1.6, (255, 214, 90, 230)), (2.6, (255, 160, 50, 110))))
    dot_image('smoke', 8, ((1.8, (34, 18, 52, 210)), (3.0, (58, 30, 90, 160)), (4.2, (92, 48, 140, 80))))
    # 대시가 지나간 자리. 주인공은 금빛, 보스는 보랏빛이다.
    streak_image('streak_gold', (255, 200, 80))
    streak_image('streak_violet', (150, 80, 240))
    seal_image()
    # 알파 채널이 없으면 SDL이 opacify를 무시해 화면이 보라색으로 꽉 찬다.
    Image.new('RGBA', (4, 4), (120, 56, 210, 255)).save(os.path.join(OUT, 'violet.png'))


if __name__ == '__main__':
    main()

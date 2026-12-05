"""최종 보스(프롤로그의 그림자 검사, 기본형)의 그림을 assets/monster와 assets/fx에 만든다.

실행: python tools/make_final_boss_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

원본은 tools/monster_src/final_boss/anim에 있다.
- base256.png: 확정 디자인 design_192를 256 칸에 놓은 것(prep.py). 발은 y 248, 발 가운데는 x 132, 왼쪽을 본다.
- raw/<동작>_*.png: base256(또는 이어지는 자세)에서 시작한 PixelLab pixminimax 동작. 0번은 넣은 그림 그대로다.
  sit29_0은 design_192를 edit_image_pro_flash로 옥좌에 앉힌 자세이고, stand는 그 자세(sit256)에서 일어나 base256으로 끝난다.
  release는 charge 마지막 프레임에서, pass는 dash 마지막 프레임에서 이어진다.
폭발, 불꽃, 먼지가 몸을 덮은 프레임은 빼고, 몸에서 떨어진 이펙트 덩어리는 지운다. 칼을 휘두를 때의 보랏빛 잔상은 남긴다.

만드는 것
- final_<동작>.png: 256 칸 가로 줄. final_<동작>_flash.png: 맞았을 때 겹쳐 그리는 흰 실루엣.
- final_sit_shadow.png: 앉은 자세를 프롤로그처럼 검은 실루엣과 보랏빛 테두리로 칠한 그림자. 옥좌에 서서히 나타날 때 쓴다.
- fx/final-wave.*, fx/final-aura.*: 스테이지 3 참격 불길(wave-fire-s3-l2)과 기운(wave-aura-s3)을 보랏빛 램프로 바꾼 것.
- fx/final-shield.*: 플레이어 방어막(divine-shield)의 금빛을 보랏빛으로 돌린 것. 색이 많아 램프 대신 색상만 바꾼다.
"""
import colorsys
import json
import os

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TOOLS, 'monster_src', 'final_boss', 'anim')
OUT = os.path.join(TOOLS, '..', 'assets', 'monster')
FX = os.path.join(TOOLS, '..', 'assets', 'fx')
FRAME = 256
# (원본 동작 이름, 쓸 프레임)
ANIMS = {
    'idle': ('idle', (0, 1, 2, 3, 4, 5, 6, 7)),
    'sit': ('stand', (0,)),
    'stand': ('stand', (0, 1, 2, 3, 4, 5, 6, 7, 8)),
    'slash': ('slash', (0, 1, 2, 3, 4, 5, 6, 7, 8)),
    'charge': ('charge', (0, 1, 2, 5, 6, 7, 8)),
    'release': ('release', (3, 4, 5, 6, 7, 8)),
    'dash': ('dash', (3, 7, 8)),
    'pass': ('pass', (0, 1, 2, 3, 4, 5, 6, 7, 8)),
    'guard': ('guard', (2, 3, 6, 7, 8)),
    'slam': ('slam', (1, 2, 3, 4, 6, 7, 8)),
    'hurt': ('hurt', (3, 4)),
    'death': ('death', (0, 1, 2, 5, 6, 7, 8)),
}
SPECK_SIZE = 8
# 발밑의 먼지는 발에 붙어 있어 덩어리로 지울 수 없으므로 이 높이 아래의 먼지 색은 모두 지운다.
FLOOR_DUST_Y = 200
SHADOW_FILL = (8, 6, 11)
SHADOW_RIM = (64, 30, 110)
SHADOW_GLOW = (196, 150, 255)
FLASH_COLOR = (255, 255, 255)
SHIELD_HUE = 0.76
VIOLET_RAMP = ((24, 6, 40), (52, 14, 86), (86, 24, 140), (118, 40, 190), (150, 70, 226), (182, 110, 246), (214, 160, 255), (244, 224, 255))


def is_effect(color):
    """폭발(빨강), 불꽃(주황·노랑), 먼지(밝은 회색) 색이면 참이다. 캐릭터는 검정, 남색, 보라, 살색이다."""
    r, g, b, _ = color
    red = r >= 140 and g < 80 and b < 80
    fire = r >= 180 and g >= 100 and b < 90
    dust = min(r, g, b) >= 150 and max(r, g, b) - min(r, g, b) < 40
    return red or fire or dust


def parts_of(frame):
    w, h = frame.size
    px = frame.load()
    seen = set()
    parts = []
    for sy in range(h):
        for sx in range(w):
            if (sx, sy) in seen or px[sx, sy][3] == 0:
                continue
            part, stack = [], [(sx, sy)]
            seen.add((sx, sy))
            while stack:
                x, y = stack.pop()
                part.append((x, y))
                for nx in (x - 1, x, x + 1):
                    for ny in (y - 1, y, y + 1):
                        if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and px[nx, ny][3]:
                            seen.add((nx, ny))
                            stack.append((nx, ny))
            parts.append(part)
    return parts


def is_flame(color):
    """칼끝에 붙어 나온 불꽃. 캐릭터에는 없는 새빨강이나 살색보다 채도가 훨씬 높은 주황이다."""
    r, g, b, _ = color
    return (r >= 170 and g < 60 and b < 60) or (r >= 200 and b < 80 and (r - b) / r > 0.6 and g >= 60)


def is_dust(color):
    """발밑 먼지의 무채색 회색. 캐릭터의 발과 옷자락은 이보다 어두운 남색이다."""
    r, g, b, _ = color
    return max(r, g, b) - min(r, g, b) <= 8 and (r + g + b) / 3 >= 45


def drop_effects(frame):
    px = frame.load()
    for y in range(FRAME):
        for x in range(FRAME):
            color = px[x, y]
            if color[3] and (is_flame(color) or (y >= FLOOR_DUST_Y and is_dust(color))):
                px[x, y] = (0, 0, 0, 0)
    parts = parts_of(frame)
    body = max(parts, key=len)
    for part in parts:
        if part is body:
            continue
        effect = sum(is_effect(px[x, y]) for x, y in part)
        if len(part) < SPECK_SIZE or effect * 2 > len(part):
            for x, y in part:
                px[x, y] = (0, 0, 0, 0)
    return frame


def load(name, index):
    return drop_effects(Image.open(os.path.join(SRC, 'raw', f'{name}_{index}.png')).convert('RGBA'))


def save_strip(name, frames):
    strip = Image.new('RGBA', (FRAME * len(frames), FRAME), (0, 0, 0, 0))
    for i, frame in enumerate(frames):
        strip.alpha_composite(frame, (i * FRAME, 0))
    strip.save(os.path.join(OUT, f'{name}.png'))
    return strip


def recolor(image, fill, rim=None, glow=None):
    """불투명한 픽셀을 fill로 칠한다. rim이 있으면 투명한 곳에 닿은 테두리를, glow가 있으면 밝은 보랏빛(눈, 칼날)을 그 색으로 칠한다."""
    out = image.copy()
    src, px = image.load(), out.load()
    w, h = image.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = src[x, y]
            if a == 0:
                continue
            color = fill
            if glow and b >= 170 and r >= 110 and g < 130:
                color = glow
            elif rim and any(not (0 <= nx < w and 0 <= ny < h) or src[nx, ny][3] == 0
                             for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))):
                color = rim
            px[x, y] = color + (a,)
    return out


def copy_sheet_json(source, name):
    with open(os.path.join(FX, f'{source}.json'), encoding='utf-8') as f:
        data = json.load(f)
    for frame in data['frames']:
        frame['filename'] = frame['filename'].replace(source, name)
    data['meta']['image'] = f'{name}.png'
    with open(os.path.join(FX, f'{name}.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f)


def violet_sheet(source, name):
    """fire 램프로 그린 pixelfx 시트를 밝기 순서대로 보랏빛 램프에 옮긴다."""
    image = Image.open(os.path.join(FX, f'{source}.png')).convert('RGBA')
    colors = sorted({p[:3] for p in image.get_flattened_data() if p[3]}, key=lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2])
    ramp = VIOLET_RAMP[:len(colors)]
    mapping = dict(zip(colors, ramp))
    px = image.load()
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, a = px[x, y]
            if a:
                px[x, y] = mapping[(r, g, b)] + (a,)
    image.save(os.path.join(FX, f'{name}.png'))
    copy_sheet_json(source, name)
    print(name, len(colors), 'colors')


def hue_sheet(source, name, hue):
    """pixelfx 시트의 색상만 hue로 바꾸고 채도와 밝기는 그대로 둔다."""
    image = Image.open(os.path.join(FX, f'{source}.png')).convert('RGBA')
    px = image.load()
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, a = px[x, y]
            if a:
                _, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
                r, g, b = colorsys.hsv_to_rgb(hue, s, v)
                px[x, y] = (round(r * 255), round(g * 255), round(b * 255), a)
    image.save(os.path.join(FX, f'{name}.png'))
    copy_sheet_json(source, name)
    print(name)


def main():
    for name, (source, picks) in ANIMS.items():
        frames = [load(source, i) for i in picks]
        strip = save_strip(f'final_{name}', frames)
        recolor(strip, FLASH_COLOR).save(os.path.join(OUT, f'final_{name}_flash.png'))
        print(name, len(frames), 'frames')
    sit = Image.open(os.path.join(OUT, 'final_sit.png')).convert('RGBA')
    recolor(sit, SHADOW_FILL, SHADOW_RIM, SHADOW_GLOW).save(os.path.join(OUT, 'final_sit_shadow.png'))
    violet_sheet('wave-fire-s3-l2', 'final-wave')
    violet_sheet('wave-aura-s3', 'final-aura')
    hue_sheet('divine-shield', 'final-shield', SHIELD_HUE)


if __name__ == '__main__':
    main()

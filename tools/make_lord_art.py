"""스테이지 1 매복의 우두머리 검귀 그림을 게임용 스트립으로 만든다.

실행: python tools/make_lord_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

tools/monster_src/villain/<시트>.png 는 animate_image_pixminimax 결과(128px, 0번은 입력 프레임)를 이어 붙인 것이다.
face.png 는 등장 연출의 얼굴 클로즈업(96px)이다. 참격 그림은 여기서 초승달 모양으로 직접 그린다.
"""
import json
import os
import random

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TOOLS, 'monster_src', 'villain')
OUT = os.path.join(TOOLS, '..', 'assets', 'monster')
# 검귀와 싸우는 스테이지 1의 플레이어 그림. 기를 모으는 charge에 푸른 기운을 만든다.
PLAYER_ART = os.path.join(TOOLS, '..', 'assets', 'player', 'stage1')

# (저장 이름, 시트, 쓸 프레임). 휘두르는 프레임의 붉은 칼자국(스미어)은 남긴다.
STRIPS = (
    ('idle', 'idle', (0, 1, 2, 3, 4, 5, 6, 7)),
    # 함께 달리는 동안 플레이어를 보며 뒤로 뛰어 물러난다. 웅크림, 공중 4장, 착지, 일어섬, 선 자세 순서다.
    ('hop', 'hop', (1, 2, 3, 4, 5, 6, 7, 0)),
    ('low_windup', 'low', (1, 2, 3, 4)),
    ('low_strike', 'low', (5,)),
    ('low_recover', 'low', (6, 7, 8)),
    ('high_windup', 'high', (1, 2, 3, 4)),
    ('high_strike', 'high', (5,)),
    ('high_recover', 'high', (6, 7, 8)),
    ('charge', 'charge', (1, 2, 3)),
    ('charge_hold', 'charge', (4, 5, 6, 7, 8)),
    ('special', 'special', (1, 2)),
    ('special_hold', 'special', (3, 4, 5)),
    ('special_recover', 'special', (6, 7, 8)),
    # 1~3번은 생성기가 그린 폭발이 몸을 덮어 뺀다. 4번에 남은 불똥은 is_spark로 지운다.
    ('hit', 'hit', (4, 5, 6, 7, 8)),
    ('death', 'death', (1, 2, 3, 4, 5, 6, 7, 8)),
    ('rage', 'rage', (1, 2, 3, 4, 5, 6, 7, 8)),
)
# 얼굴 클로즈업에 쓸 프레임. 0: 차가운 눈빛, 3-6: 눈이 가늘어짐, 7: 눈이 붉게 번쩍, 8: 포효.
FACE_FRAMES = (0, 3, 5, 6, 7, 8)
FACE_FLASH = 0.75
# 기를 모으는 동안 몸 둘레에서 피어오르는 기운. 실루엣을 넓혀 그린다. 검귀는 붉게, 맞받아치는 플레이어는 대조되게 푸르게 그린다.
# (띠 두께, 불꽃 혀의 최대 길이, 위쪽 가장자리에서 불꽃 혀가 솟는 비율). 그림 px다.
AURA_SHAPE = (3, 12, 0.18)
AURA_COLORS = ((90, 8, 24), (176, 16, 48), (232, 38, 61), (255, 110, 110))
PLAYER_AURA_COLORS = ((12, 32, 96), (24, 86, 210), (58, 156, 255), (160, 220, 255))
# 플레이어는 맞받아치기에서 초록 칸을 맞춘 횟수(0~3단)마다 기운이 커진다. 단계마다 AURA_SHAPE와 같은 모양값이다.
PLAYER_AURA_LEVELS = ((3, 12, 0.18), (4, 15, 0.24), (6, 19, 0.3), (8, 24, 0.36))
# 플레이어의 charge는 높이 든 칼이 그림 맨 위에 닿으므로 가장 큰 기운이 위로 솟을 여백(화면 px)을 더 두고,
# charge 프레임마다 불꽃 혀의 자리가 다른 그림을 이만큼씩 만들어 번갈아 그린다. player.py의 AURA_PAD, AURA_FLICKER와 같다.
PLAYER_AURA_PAD = 72
PLAYER_AURA_FLICKER = 4

# 참격은 왼쪽(플레이어 쪽)으로 볼록한 초승달이다. 바깥 타원 안에서 오른쪽으로 민 안쪽 타원을 빼서 만들고,
# 바깥 가장자리에서 안으로 들어갈수록 밝아진다. (이름, 폭, 높이, 안쪽 타원을 미는 거리, 바깥에서부터의 색, 오른쪽을 보는지)
WAVES = (
    ('lord_wave_low', 52, 26, 11, ('3a0610', '7a1028', 'e8263d', 'e8263d', 'ff8a8a', 'ffe8e8'), False),
    ('lord_wave_high', 30, 68, 10, ('3a0610', '7a1028', 'e8263d', 'e8263d', 'ff8a8a', 'ffe8e8'), False),
    ('lord_wave_special', 64, 128, 18, ('12030a', '4a0614', '9a0c2a', 'e8263d', 'ff4a5a', 'ff9a9a', 'ffe8e8'), False),
    ('player_wave', 72, 144, 20, ('4a2a08', '9a6410', 'e0a020', 'ffc93c', 'ffe27a', 'fff6c8', 'ffffff'), True),
    # 두 번 맞춰 필살 참격과 맞부딪혀 함께 사라지는 참격
    ('player_wave_mid', 56, 112, 15, ('4a2a08', '9a6410', 'e0a020', 'ffc93c', 'ffe27a', 'ffffff'), True),
    # 맞부딪혀 지면 쓰러질 만큼 작은 플레이어 참격
    ('player_wave_weak', 40, 80, 10, ('4a2a08', '9a6410', 'e0a020', 'ffe27a', 'ffffff'), True),
)
WAVE_FRAMES = 4
# 먼지를 찾는 높이(이 줄부터 아래)와 밝기. 갑옷의 가장 밝은 회색보다 밝다.
DUST_TOP = 100
DUST_LIGHT = 200


def is_spark(r, g, b):
    # 노랑·주황 불꽃. 망토의 와인색과 칼날의 빨강은 남긴다.
    return r > 180 and g > 110 and b < 120


def drop_small_blobs(img, min_size):
    w, h = img.size
    px = img.load()
    seen = set()
    for sy in range(h):
        for sx in range(w):
            if px[sx, sy][3] == 0 or (sx, sy) in seen:
                continue
            blob, stack = [], [(sx, sy)]
            seen.add((sx, sy))
            while stack:
                x, y = stack.pop()
                blob.append((x, y))
                for nx in (x - 1, x, x + 1):
                    for ny in (y - 1, y, y + 1):
                        if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and px[nx, ny][3] > 0:
                            seen.add((nx, ny))
                            stack.append((nx, ny))
            if len(blob) < min_size:
                for x, y in blob:
                    px[x, y] = (0, 0, 0, 0)


def clean(frame, sparks):
    px = frame.load()
    for y in range(frame.height):
        for x in range(frame.width):
            r, g, b, a = px[x, y]
            if a < 200 or (sparks and is_spark(r, g, b)):
                px[x, y] = (0, 0, 0, 0)
            else:
                px[x, y] = (r, g, b, 255)
    if sparks:
        drop_small_blobs(frame, 12)
    return frame


def clean_dust(frame):
    """발밑에서 피어오른 흰 먼지를 지운다. 흰 머리카락은 위쪽에 있어 남는다.
    발에 붙은 먼지는 색으로 지우고, 떨어져 나간 먼지 덩어리(몸은 2000px 넘는 한 덩어리)는 크기로 지운다."""
    clean(frame, False)
    px = frame.load()
    for y in range(DUST_TOP, frame.height):
        for x in range(frame.width):
            if px[x, y][3] and min(px[x, y][:3]) > DUST_LIGHT:
                px[x, y] = (0, 0, 0, 0)
    drop_small_blobs(frame, 100)
    return frame


def frames_of(sheet):
    src = Image.open(os.path.join(SRC, f'{sheet}.png')).convert('RGBA')
    size = src.height
    return [src.crop((i * size, 0, (i + 1) * size, size)) for i in range(src.width // size)]


def save_strip(name, frames):
    size = frames[0].height
    out = Image.new('RGBA', (frames[0].width * len(frames), size))
    for i, frame in enumerate(frames):
        out.paste(frame, (i * frame.width, 0))
    out.save(os.path.join(OUT, f'{name}.png'))
    print(f'{name}.png  {len(frames)} frames')


def make_aura(frame, seed, colors=AURA_COLORS, shape=AURA_SHAPE):
    """실루엣 둘레에 띠를 넓혀 그리고, 위로 피어오르듯 위쪽 가장자리를 들쭉날쭉하게 늘인다. shape는 AURA_SHAPE 꼴이다."""
    radius, tongue, chance = shape
    rng = random.Random(seed)
    w, h = frame.size
    src = frame.load()
    body = {(x, y) for y in range(h) for x in range(w) if src[x, y][3]}
    aura = Image.new('RGBA', (w, h))
    px = aura.load()
    for x, y in body:
        for dx in range(-radius, radius + 1):
            for dy in range(-radius - 2, radius + 1):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in body and dx * dx + dy * dy <= (radius + 1) ** 2:
                    # 몸에 붙은 쪽이 밝고 바깥으로 갈수록 어둡다. 가장 밝은 색은 불꽃 혀에만 쓴다.
                    dist = max(abs(dx), abs(dy))
                    px[nx, ny] = colors[max(0, round(2 * (radius - dist) / (radius - 1)))] + (255,)
    # 위로 솟는 불꽃 혀
    tops = {}
    for x, y in body:
        tops[x] = min(tops.get(x, h), y)
    for x, top in tops.items():
        if rng.random() < chance:
            length = rng.randint(4, tongue)
            for i in range(length):
                ny = top - radius - i
                if 0 <= ny:
                    px[x, ny] = colors[min(len(colors) - 1, 1 + i * 3 // length)] + (255,)
    return aura


def make_player_aura():
    """PLAYER_AURA_LEVELS 단계마다 플레이어 charge 프레임별로 PLAYER_AURA_FLICKER장의 푸른 기운을 만든다.
    플레이어 그림은 화면 크기 그대로라, 검귀(2배로 그림)와 픽셀 크기를 맞추려고 절반 크기 실루엣에 기운을 그린 뒤 2배로 키운다."""
    with open(os.path.join(PLAYER_ART, 'meta.json'), encoding='utf-8') as f:
        frame_w = json.load(f)['frame_w']
    src = Image.open(os.path.join(PLAYER_ART, 'charge.png')).convert('RGBA')
    h = src.height + PLAYER_AURA_PAD
    half_w, half_h = (frame_w + 1) // 2, (h + 1) // 2
    count = src.width // frame_w
    halves = []
    for i in range(count):
        body = Image.new('RGBA', (half_w * 2, half_h * 2))
        body.paste(src.crop((i * frame_w, 0, (i + 1) * frame_w, src.height)), (0, PLAYER_AURA_PAD))
        # 2x2 칸 안에 몸이 한 픽셀이라도 있으면 절반 크기 실루엣에서 몸으로 본다.
        mask = body.getchannel('A').point(lambda a: 255 if a else 0).reduce(2).point(lambda a: 255 if a else 0)
        half = Image.new('RGBA', mask.size, (255, 255, 255, 0))
        half.putalpha(mask)
        halves.append(half)
    for level, shape in enumerate(PLAYER_AURA_LEVELS):
        out = Image.new('RGBA', (frame_w * count * PLAYER_AURA_FLICKER, h))
        for i, half in enumerate(halves):
            for v in range(PLAYER_AURA_FLICKER):
                aura = make_aura(half, i * 10 + v, PLAYER_AURA_COLORS, shape).resize((half_w * 2, half_h * 2), Image.NEAREST)
                out.paste(aura.crop((0, 0, frame_w, h)), ((i * PLAYER_AURA_FLICKER + v) * frame_w, 0))
        out.save(os.path.join(PLAYER_ART, f'charge_aura_{level}.png'))
        print(f'player/stage1/charge_aura_{level}.png  {out.width // frame_w} frames')


def hex_color(text):
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def make_wave(w, h, shift, colors, seed):
    rng = random.Random(seed)
    img = Image.new('RGBA', (w, h))
    px = img.load()
    rx, ry = w / 2 - 1, h / 2 - 1
    cx, cy = w / 2 - 0.5, h / 2 - 0.5
    layers = len(colors)
    for y in range(h):
        for x in range(w):
            dx, dy = x - cx, y - cy
            # 바깥 가장자리와 안쪽 가장자리 중 가까운 쪽에서 들어온 깊이로 색을 정해 가운데가 가장 밝다.
            # 안쪽 타원은 오른쪽으로 밀고 조금 작게 잡아 양 끝이 뾰족해진다.
            outer = max((k for k in range(layers) if (dx / (rx - k)) ** 2 + (dy / (ry - k)) ** 2 <= 1), default=None)
            if outer is None:
                continue
            inner = 0
            while inner < layers and ((dx - shift) / (rx - 1 + inner)) ** 2 + (dy / (ry - 1 + inner)) ** 2 > 1:
                inner += 1
            if inner == 0:
                continue
            px[x, y] = hex_color(colors[min(outer, inner - 1)]) + (255,)
    # 뒤쪽(오른쪽)으로 흩날리는 불티
    for _ in range(max(4, w * h // 160)):
        x = rng.randint(int(cx), w - 1)
        y = rng.randint(0, h - 1)
        if px[x, y][3] == 0:
            px[x, y] = hex_color(colors[rng.randint(1, 3)]) + (255,)
    return img


def main():
    sheets = {}
    for name, sheet, indices in STRIPS:
        frames = sheets.setdefault(sheet, frames_of(sheet))
        if name == 'hop':
            save_strip(f'lord_{name}', [clean_dust(frames[i].copy()) for i in indices])
        else:
            save_strip(f'lord_{name}', [clean(frames[i].copy(), name == 'hit') for i in indices])

    hold = frames_of('charge')
    save_strip('lord_aura', [make_aura(clean(hold[i].copy(), False), i) for i in (4, 5, 6, 7, 8)])
    make_player_aura()

    faces = [clean(frame, False) for frame in frames_of('face')]
    chosen = [faces[i] for i in FACE_FRAMES]
    save_strip('lord_face', chosen)
    flashes = []
    for frame in chosen:
        flash = frame.copy()
        px = flash.load()
        for y in range(flash.height):
            for x in range(flash.width):
                r, g, b, a = px[x, y]
                if a:
                    px[x, y] = tuple(int(c + (255 - c) * FACE_FLASH) for c in (r, g, b)) + (255,)
        flashes.append(flash)
    save_strip('lord_face_flash', flashes)

    for name, w, h, shift, colors, facing_right in WAVES:
        frames = []
        for i in range(WAVE_FRAMES):
            # 프레임마다 두께가 조금씩 바뀌어 일렁인다.
            frame = make_wave(w, h, shift + (i % 2) - 0.5, colors, i)
            frames.append(frame.transpose(Image.FLIP_LEFT_RIGHT) if facing_right else frame)
        save_strip(name, frames)


if __name__ == '__main__':
    main()

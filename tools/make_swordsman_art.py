"""PixelLab으로 만든 검사 애니메이션을 게임용 스트립으로 나눈다.

실행: python tools/make_swordsman_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

tools/monster_src/swordsman/<시트>.png 는 animate_image_pixminimax 결과를 정사각 프레임으로 이어 붙인 것이다(0번은 입력 프레임).
프레임 크기는 시트 높이다. 기본 동작은 96px, 머리와 상체가 멀리 날아가는 마무리 죽음은 128px이다.
First Cut처럼 공격을 예비 / 타격 / 여운으로 나눠 따로 저장하고, 게임에서 구간마다 다른 시간 동안 재생한다.
"""
import os

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TOOLS, 'monster_src', 'swordsman')
OUT = os.path.join(TOOLS, '..', 'assets', 'monster')

PALETTE = ('0d0a12 211b2b 3c3549 5f586b 8d8798 c4bfcc f5f1e8 363c3b 535c5b 77807e 1e2230 303648 4a5266 '
           '261719 40292a 5c4243 7a1028 d9a07f e8263d ff7a2e ffc93c 6a3be0 a070ff 29c8ff').split()
PALETTE = [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in PALETTE]

# (저장 이름, 시트, 쓸 프레임, 몸에서 떨어진 덩어리를 지울 최소 크기, 지울 색)
# 지울 색: 'spark'는 생성기가 그려 넣은 노랑·주황 불꽃, 'white'는 마무리 죽음의 흰 칼자국(플레이어 동작에 이미 칼자국이 있다).
# 타격 프레임의 칼 궤적(스미어)은 First Cut 원칙대로 남긴다.
STRIPS = (
    ('walk', 'walk', (1, 2, 3, 4, 5, 6, 7, 8), 0, None),
    ('high_windup', 'high', (1, 2, 3), 0, None),
    ('high_strike', 'high', (7,), 0, None),
    ('high_recover', 'high', (8, 0), 0, None),
    ('mid_windup', 'mid', (1, 2, 5), 0, None),
    ('mid_strike', 'mid', (6,), 0, None),
    ('mid_recover', 'mid', (7, 8, 0), 0, None),
    # 막힐 때 생성기가 그려 넣은 불꽃과 속도선은 지우고 게임의 shield-block 이펙트로 그린다.
    ('stagger', 'stagger', (2, 3, 4), 20, 'spark'),
    ('death', 'death', (1, 2, 3, 4, 5, 6), 15, None),
    # 목이 잘려 머리가 날아가고 몸이 쓰러진다. 떨어져 나간 머리와 핏방울도 남겨야 하므로 덩어리를 지우지 않는다.
    ('death_neck', 'death_neck', (1, 2, 3, 4, 5, 6, 7, 8), 0, 'white'),
    # 허리가 잘려 상체가 미끄러져 떨어지고 다리가 무너진다.
    ('death_torso', 'death_torso', (1, 2, 3, 4, 5, 6, 7, 8), 0, 'white'),
)


def is_spark(r, g, b):
    # 노랑·주황 불꽃. 몸의 와인색 띠(빨강)는 남긴다.
    return r > 180 and g > 110 and b < 120


def is_white(r, g, b):
    # 칼자국의 흰색. 갑옷의 가장 밝은 회색(#c4bfcc)보다 밝다.
    return min(r, g, b) > 225


REMOVE = {'spark': is_spark, 'white': is_white}


def nearest(color):
    return min(PALETTE, key=lambda p: sum((a - b) ** 2 for a, b in zip(p, color)))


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


def clean(frame, min_blob, remove):
    px = frame.load()
    cache = {}
    for y in range(frame.height):
        for x in range(frame.width):
            r, g, b, a = px[x, y]
            if a < 200 or (remove and REMOVE[remove](r, g, b)):
                px[x, y] = (0, 0, 0, 0)
                continue
            if (r, g, b) not in cache:
                cache[r, g, b] = nearest((r, g, b))
            px[x, y] = cache[r, g, b] + (255,)
    if min_blob:
        drop_small_blobs(frame, min_blob)
    return frame


def main():
    for name, sheet, frames, min_blob, remove in STRIPS:
        src = Image.open(os.path.join(SRC, f'{sheet}.png')).convert('RGBA')
        size = src.height
        out = Image.new('RGBA', (size * len(frames), size))
        for i, index in enumerate(frames):
            frame = src.crop((index * size, 0, (index + 1) * size, size))
            out.paste(clean(frame, min_blob, remove), (i * size, 0))
        out.save(os.path.join(OUT, f'swordsman_{name}.png'))
        print(f'swordsman_{name}.png  {len(frames)} frames')


if __name__ == '__main__':
    main()

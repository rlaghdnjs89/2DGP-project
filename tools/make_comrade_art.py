"""봄 차원(memories.SpringDuel)의 꿈속 동료 세 명을 PixelLab 애니메이션에서 게임용 스트립으로 나눈다.

실행: python tools/make_comrade_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

tools/monster_src/comrades/<동료>_<시트>.png 는 animate_image_pixminimax 결과를 96px 정사각 프레임으로 이어 붙인 것이다(0번은 입력 프레임).
디자인(<동료>_design.png)은 create_image_pro_flash 64x64에 3단계 주인공을 적 크기로 줄여 서쪽을 보게 한 그림(style_anchor.png)을 스타일로 줘서 그렸고,
검사(tools/make_swordsman_art.py)와 같은 자리(96px 캔버스의 (24, 32))에 놓고 움직였다. 꿈속 동료라 목·허리 마무리 죽음 없이 무릎 꿇고 쓰러진다.
"""
import os

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TOOLS, 'monster_src', 'comrades')
OUT = os.path.join(TOOLS, '..', 'assets', 'monster')
SIZE = 96

# 동료마다 (저장 이름, 시트, 쓸 프레임). 타격 프레임의 칼 궤적은 검사처럼 남긴다. 막히는 동작의 앞 프레임은 생성기가 그린 큰 불꽃이 몸을 가려 뺀다.
PICKS = {
    'eldest': {'high': ((1, 2, 3), (5,), (6, 7)), 'mid': ((1, 2, 3), (4,), (5, 6, 7))},
    'youngest': {'high': ((1, 2, 3), (5,), (6, 7)), 'mid': ((1, 2, 3), (4,), (5, 6, 7))},
    'woman': {'high': ((1, 2, 3), (5,), (6, 7)), 'mid': ((2, 3, 4), (6,), (7, 8))},
}
WALK = (1, 2, 3, 4, 5, 6, 7, 8)
STAGGER = (3, 4)
DEATH = (1, 2, 3, 4, 5, 6, 7, 8)


def is_spark(r, g, b):
    # 막힐 때 생성기가 그려 넣은 노랑·주황 불꽃. 황토색 하카마보다 채도가 높다.
    return r > 220 and g > 120 and b < 80


def is_blood(r, g, b):
    # 쓰러질 때 튄 핏자국. 꿈속 동료는 피를 흘리지 않는다.
    return r > 140 and g < 70 and b < 70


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


def clean(frame, remove=None, min_blob=0):
    px = frame.load()
    for y in range(frame.height):
        for x in range(frame.width):
            r, g, b, a = px[x, y]
            if a < 200 or (remove and remove(r, g, b)):
                px[x, y] = (0, 0, 0, 0)
            else:
                px[x, y] = (r, g, b, 255)
    if min_blob:
        drop_small_blobs(frame, min_blob)
    return frame


def save_strip(who, name, sheet, frames, remove=None, min_blob=0):
    src = Image.open(os.path.join(SRC, f'{who}_{sheet}.png')).convert('RGBA')
    out = Image.new('RGBA', (SIZE * len(frames), SIZE))
    for i, index in enumerate(frames):
        frame = src.crop((index * SIZE, 0, (index + 1) * SIZE, SIZE))
        out.paste(clean(frame, remove, min_blob), (i * SIZE, 0))
    out.save(os.path.join(OUT, f'comrade_{who}_{name}.png'))


def main():
    for who, picks in PICKS.items():
        save_strip(who, 'walk', 'walk', WALK)
        for attack in ('high', 'mid'):
            for phase, frames in zip(('windup', 'strike', 'recover'), picks[attack]):
                save_strip(who, f'{attack}_{phase}', attack, frames)
        save_strip(who, 'stagger', 'stagger', STAGGER, is_spark, 20)
        save_strip(who, 'death', 'death', DEATH, is_blood, 6)
        print(f'comrade_{who}_*.png')


if __name__ == '__main__':
    main()

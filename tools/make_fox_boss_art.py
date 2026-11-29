"""PixelLab으로 만든 스테이지 2 보스(구미호 무녀) 애니메이션을 게임용 스트립으로 나눈다.

실행: python tools/make_fox_boss_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

tools/monster_src/fox_boss/ 의 만든 과정:
- concept.png: 사용자가 준 초록 배경 원화. 배경과 떠 있는 부적, 소용돌이를 지우고 252x134로 줄여 style_image로 넣었다.
- design.png: create_image_pro_flash 256x148 (seed 41). 사용자가 이 디자인으로 확정했다. base256.png는 256x256 캔버스에 올린 것.
- float/: animate_image_pixminimax 8프레임, 처음과 끝을 base256으로 고정한 떠 있기 반복 (seed 11). 0번은 입력 프레임, 8번은 0번과 같다.
- cast/: 같은 방식의 시전 (seed 7). 1-4: 방울을 머리 위로 들어 흔든다. 5는 흰 폭발이, 6-7은 분홍 고리가 몸을 덮고 방울이 사라져 쓰지 않는다.
- swing/: cast 4번에서 base256까지 방울을 앞으로 휘두르는 4프레임 (seed 23). 1: 휘두르는 잔상, 2: 앞으로 겨눔.
  2번은 둘레에 점선 고리가 붙고 방울이 사라져서, 떨어진 작은 조각을 지우고 base256의 방울을 손에 다시 붙인다.
- appear/: 첫 등장 포즈. 처음과 끝을 base256으로 고정하고 아홉 꼬리를 부채처럼 활짝 펼치며 방울을 높이 드는 8프레임 (seed 5).
- defeat/: 처치. base256에서 시작해 칼에 맞아 뒤로 젖혀지고 방울을 놓친 채 꼬리가 늘어지며 무릎 꿇는 8프레임 (seed 13).
  1-3번의 붉은 핏방울은 지운다. 마지막 프레임(무릎 꿇음)을 보랏빛 조각으로 흩어지는 사망 스트립의 시작으로 쓴다.
- throw/: 부적 던지기. 처음과 끝을 base256으로 고정하고 붉은 부채를 펼쳐 앞으로 휘두르는 8프레임 (seed 29).
"""
import os
import sys

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from make_art import save, strip, tint_all, witch_death_frames  # noqa: E402
from make_swordsman_art import drop_small_blobs  # noqa: E402

SRC = os.path.join(TOOLS, 'monster_src', 'fox_boss')
# 256 캔버스에서 몸통(판정 상자) 가운데의 x. 게임의 boss.x가 이 세로줄이다.
BODY_X = 64
# 겨누는 프레임에서 사라진 방울과 끈. 팔이 기본 자세보다 2px 오른쪽에 있다.
BELL_BOX = (0, 97, 16, 122)
BELL_SHIFT = 2
MIN_BLOB = 60


def load(*parts):
    return Image.open(os.path.join(SRC, *parts)).convert('RGBA')


def point_frame():
    img = load('swing', '2.png')
    drop_small_blobs(img, MIN_BLOB)
    base = load('base256.png')
    px, bp = img.load(), base.load()
    for y in range(BELL_BOX[1], BELL_BOX[3]):
        for x in range(BELL_BOX[0], BELL_BOX[2]):
            if bp[x, y][3] and not px[x + BELL_SHIFT, y][3]:
                px[x + BELL_SHIFT, y] = bp[x, y]
    return img


def defeat_frame(i):
    img = load('defeat', f'{i}.png')
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            # 핏방울: 몸에 없는 진한 빨강
            if a and r > 120 and r > g * 2.2 and r > b * 2:
                px[x, y] = (0, 0, 0, 0)
    drop_small_blobs(img, MIN_BLOB)
    return img


def main():
    strips = {
        'float': [load('float', f'{i}.png') for i in range(8)],
        'cast': [load('cast', f'{i}.png') for i in (1, 2, 3, 4)] + [load('swing', '1.png'), point_frame()],
        'appear': [load('appear', f'{i}.png') for i in range(1, 8)],
        'defeat': [defeat_frame(i) for i in range(1, 9)],
        'throw': [load('throw', f'{i}.png') for i in range(1, 8)],
    }
    box = None
    for frames in strips.values():
        for f in frames:
            b = f.getbbox()
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    # 몸통이 프레임 가운데에 오도록 좌우를 같은 폭으로 자른다.
    half = max(BODY_X - box[0], box[2] - BODY_X)
    crop = (BODY_X - half, box[1], BODY_X + half, box[3])

    def cut(img):
        out = Image.new('RGBA', (crop[2] - crop[0], crop[3] - crop[1]))
        out.alpha_composite(img.crop((max(0, crop[0]), crop[1], min(img.width, crop[2]), crop[3])), (max(0, -crop[0]), 0))
        return out
    for name, frames in strips.items():
        frames = [cut(f) for f in frames]
        save(strip(frames), f'monster/witch_{name}.png')
        save(strip([tint_all(f, (255, 255, 255)) for f in frames]), f'monster/witch_{name}_flash.png')
    save(strip(witch_death_frames(cut(defeat_frame(8)))), 'monster/witch_death.png')
    feet = 206 - crop[1]
    print('frame', crop[2] - crop[0], crop[3] - crop[1], 'feet row from top', feet)


if __name__ == '__main__':
    main()

"""PixelLab으로 만든 스테이지 1 보스(봉인의 수문장) 애니메이션을 게임용 스트립으로 나눈다.

실행: python tools/make_boss1_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

tools/monster_src/boss1/<시트>.png 는 256x256 animate_image_pixminimax 결과를 이어 붙인 것이다(0번은 입력 프레임).
- walk: 걷기 (seed 3)
- smash: 망치를 머리 위로 들었다가 내려찍고 제자리로 돌아온다 (seed 29). 6~8번은 생성기가 그린 폭발이 몸을 덮어 쓰지 않는다.
- swing: smash 5번(머리 위)에서 9번(바닥)으로 내려오는 사이를 따로 만든 것. 1번만 쓴다.
대기, 방패, 그로기는 아직 애니메이션이 없어 디자인 그대로인 walk 0번을 쓴다.
"""
import os
import sys

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from make_art import dissolve, save, strip, tint_all, tinted  # noqa: E402
from make_swordsman_art import drop_small_blobs  # noqa: E402

SRC = os.path.join(TOOLS, 'monster_src', 'boss1')
SIZE = 256
# 방패와 몸통 사이가 프레임 가운데에 오게 자른다. 게임의 boss.x가 이 세로줄이다.
CENTER_X = 118
FRAME_W = 224

STRIPS = (
    ('idle', 'walk', (0,)),
    ('walk', 'walk', (1, 2, 3, 4, 5, 6, 7, 8)),
    ('windup', 'smash', (1, 2, 3, 4, 5)),
    ('attack', 'swing', (1,)),
    ('recover', 'smash', (9, 10, 11, 12, 13, 14, 15, 16)),
    ('guard', 'walk', (0,)),
    ('groggy', 'walk', (0,)),
)
# 생성기가 남긴 불꽃과 속도선 조각. 몸에 붙지 않은 이보다 작은 덩어리를 지운다.
MIN_BLOB = 40


def load_frame(sheet, index):
    src = Image.open(os.path.join(SRC, f'{sheet}.png')).convert('RGBA')
    left = index * SIZE + CENTER_X - FRAME_W // 2
    frame = src.crop((left, 0, left + FRAME_W, SIZE))
    px = frame.load()
    for y in range(frame.height):
        for x in range(frame.width):
            if px[x, y][3] < 200:
                px[x, y] = (0, 0, 0, 0)
            else:
                px[x, y] = px[x, y][:3] + (255,)
    drop_small_blobs(frame, MIN_BLOB)
    return frame


def save_strip(name, frames):
    save(strip(frames), f'monster/boss_{name}.png')
    # 맞은 순간 같은 프레임을 흰색으로 바꿔 그린다.
    save(strip([tint_all(frame, (255, 255, 255)) for frame in frames]), f'monster/boss_{name}_flash.png')
    # 분노 상태는 온몸이 붉게 달아오른다.
    save(strip([tinted(frame, (255, 40, 30), 0.38) for frame in frames]), f'monster/boss_{name}_rage.png')


def main():
    for name, sheet, indices in STRIPS:
        save_strip(name, [load_frame(sheet, i) for i in indices])
        print(f'boss_{name}.png  {len(indices)} frames')
    body = load_frame('walk', 0)
    death = [tint_all(body, (255, 245, 255))]
    for i, (amount, tint) in enumerate(((0.15, (230, 190, 255)), (0.3, (200, 130, 255)), (0.5, (170, 100, 240)), (0.7, (130, 70, 200)), (0.88, (90, 50, 150)))):
        death.append(dissolve(body, amount, 51 + i, tint, 8 + i * 12))
    save(strip(death), 'monster/boss_death.png')
    print('boss_death.png  6 frames')


if __name__ == '__main__':
    main()

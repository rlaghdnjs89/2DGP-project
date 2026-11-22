"""PixelLab으로 만든 스테이지 1 보스(봉인의 수문장) 애니메이션을 게임용 스트립으로 나눈다.

실행: python tools/make_boss1_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

tools/monster_src/boss1/<시트>.png 는 256x256 animate_image_pixminimax 결과를 이어 붙인 것이다(0번은 입력 프레임).
- walk: 걷기 (seed 3)
- smash: 망치를 머리 위로 들었다가 내려찍고 제자리로 돌아온다 (seed 29). 6~8번은 생성기가 그린 폭발이 몸을 덮어 쓰지 않는다.
- swing: smash 5번(머리 위)에서 9번(바닥)으로 내려오는 사이를 따로 만든 것. 1번만 쓴다.
- idle: 숨 쉬기 (seed 5), guard: 방패를 앞으로 내밀고 버틴다 (seed 8), groggy: 무릎을 꿇고 망치에 기댄다 (seed 4).
- charge: 방패를 앞세우고 제자리에서 달린다 (seed 9, guard 8번을 처음과 끝으로 준 charge_base에서 시작).
- charge_stop: 달리다 멈춰 서서 숨을 고르고 제자리로 돌아온다 (seed 12, charge_base에서 base256까지).
- quake: 방패를 머리 위로 들었다가 바닥에 찍고 다시 든다 (seed 6). 8~10번은 생성기가 그린 폭발이 몸을 덮어 쓰지 않는다.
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

# 생성기가 남긴 불꽃과 속도선 조각. 몸에 붙지 않은 이보다 작은 덩어리를 지운다.
MIN_BLOB = 40
# 방패를 찍은 뒤 바닥에 흩어진 돌덩이. 게임에서는 earth-spike 이펙트가 돌을 따로 튀긴다.
ROCK_BLOB = 400

# (저장 이름, 시트, 쓸 프레임, 발밑 먼지를 지울지, 지울 덩어리 크기)
STRIPS = (
    ('idle', 'idle', (1, 2, 3, 4, 5, 6, 7, 8), False, MIN_BLOB),
    ('walk', 'walk', (1, 2, 3, 4, 5, 6, 7, 8), False, MIN_BLOB),
    ('windup', 'smash', (1, 2, 3, 4, 5), False, MIN_BLOB),
    ('attack', 'swing', (1,), False, MIN_BLOB),
    ('recover', 'smash', (9, 10, 11, 12, 13, 14, 15, 16), False, MIN_BLOB),
    # 2번은 방패에 속도선이 붙어 있다.
    ('guard', 'guard', (1, 3, 8), False, MIN_BLOB),
    # 망치가 바닥에 닿는 프레임에 먼지가 붙어 나온다. 2번은 팔 옆에 연기가, 5번은 망치 머리에 먼지가 섞여 있다.
    ('groggy', 'groggy', (1, 3, 7, 8), True, MIN_BLOB),
    ('charge', 'charge', (1, 2, 3, 4, 5, 6, 7, 8), False, MIN_BLOB),
    # 미끄러지며 망치 뒤에 이는 먼지는 동작의 일부라 남긴다. 5, 6번은 몸에 회색 연기가 덮여 있다.
    ('charge_stop', 'charge_stop', (1, 2, 3, 4, 7, 8), False, MIN_BLOB),
    ('quake_windup', 'quake', (1, 2, 3, 4, 5), False, MIN_BLOB),
    ('quake_recover', 'quake', (11, 12, 13, 14, 15, 16), False, ROCK_BLOB),
)
# 발밑 먼지를 찾는 높이. 방패의 흰 부적 술은 이보다 위에 있다.
DUST_TOP = 220


def load_frame(sheet, index, dust=False, min_blob=MIN_BLOB):
    src = Image.open(os.path.join(SRC, f'{sheet}.png')).convert('RGBA')
    left = index * SIZE + CENTER_X - FRAME_W // 2
    frame = src.crop((left, 0, left + FRAME_W, SIZE))
    px = frame.load()
    for y in range(frame.height):
        for x in range(frame.width):
            r, g, b, a = px[x, y]
            if a < 200 or (dust and y >= DUST_TOP and min(r, g, b) > 110):
                px[x, y] = (0, 0, 0, 0)
            else:
                px[x, y] = px[x, y][:3] + (255,)
    drop_small_blobs(frame, min_blob)
    return frame


def save_strip(name, frames):
    save(strip(frames), f'monster/boss_{name}.png')
    # 맞은 순간 같은 프레임을 흰색으로 바꿔 그린다.
    save(strip([tint_all(frame, (255, 255, 255)) for frame in frames]), f'monster/boss_{name}_flash.png')
    # 분노 상태는 온몸이 붉게 달아오른다.
    save(strip([tinted(frame, (255, 40, 30), 0.38) for frame in frames]), f'monster/boss_{name}_rage.png')


def main():
    for name, sheet, indices, dust, min_blob in STRIPS:
        save_strip(name, [load_frame(sheet, i, dust, min_blob) for i in indices])
        print(f'boss_{name}.png  {len(indices)} frames')
    body = load_frame('walk', 0)
    death = [tint_all(body, (255, 245, 255))]
    for i, (amount, tint) in enumerate(((0.15, (230, 190, 255)), (0.3, (200, 130, 255)), (0.5, (170, 100, 240)), (0.7, (130, 70, 200)), (0.88, (90, 50, 150)))):
        death.append(dissolve(body, amount, 51 + i, tint, 8 + i * 12))
    save(strip(death), 'monster/boss_death.png')
    print('boss_death.png  6 frames')


if __name__ == '__main__':
    main()

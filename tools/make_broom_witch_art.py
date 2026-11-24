"""PixelLab으로 만든 스테이지 2 중간 보스(빗자루 마녀) 애니메이션을 게임용 스트립으로 나눈다.

실행: python tools/make_broom_witch_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

tools/monster_src/broom_witch/ 의 만든 과정:
- user_design.png: 사용자가 준 초록 배경 디자인. 원본 픽셀 한 칸이 7.68px인 픽셀아트다.
- grid_sample.py: 그 격자대로 칸 중앙의 색을 뽑아 117x91 원래 해상도로 되돌린다(user_native.png).
- face_native.py: 원본보다 가는 안경테, 눈, 입을 한 칸씩 다시 찍는다(base_native.png). base128_v2.png는 128x128 캔버스에 올린 것.
- anim/fly_v2_*.png: animate_image_pixminimax 8프레임, 처음과 끝을 base128_v2로 고정한 비행 반복 (seed 101). 0번은 입력 프레임.
- anim/cast_v2_*.png: 같은 방식의 시전 (seed 404). 1: 손가락 들기, 2-4: 얼굴 옆으로 모으기, 5-7: 앞으로 찌르기, 8: 복귀.
- paste_face.py: 생성기가 프레임마다 바꾼 얼굴을 베이스 얼굴로 되돌린 *_face.png를 만든다. 1-7번은 이 파일을 쓴다.
"""
import os
import sys

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from make_art import save, strip, tint_all  # noqa: E402

SRC = os.path.join(TOOLS, 'monster_src', 'broom_witch', 'anim')
# 128x128 생성 캔버스에서 위 6px부터 게임 프레임(128x112)을 잘라 낸다. midboss.BROOM_FRAME_W와 같아야 한다.
FRAME_W, FRAME_H, TOP = 128, 112, 6

# (저장 이름, 시트, 쓸 프레임)
STRIPS = (
    # 0과 8은 같은 입력 프레임이라 8은 뺀다.
    ('fly', 'fly_v2', range(0, 8)),
    # 게임 cast 스트립 0-3은 쏘기 전, 4-7은 쏜 뒤에 쓴다(midboss.CAST_FIRE_FRAME).
    ('cast', 'cast_v2', range(1, 9)),
)


def load(sheet, i):
    name = f'{sheet}_{i}.png' if i in (0, 8) else f'{sheet}_{i}_face.png'
    return Image.open(os.path.join(SRC, name)).convert('RGBA').crop((0, TOP, FRAME_W, TOP + FRAME_H))


def main():
    for name, sheet, idx in STRIPS:
        frames = [load(sheet, i) for i in idx]
        save(strip(frames), f'monster/broom_{name}.png')
        save(strip([tint_all(frame, (255, 255, 255)) for frame in frames]), f'monster/broom_{name}_flash.png')
        print(name, len(frames))


if __name__ == '__main__':
    main()

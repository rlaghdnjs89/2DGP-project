"""결계 미궁의 해골(monster.Skeleton) 스트립을 assets/monster에 만든다.

실행: python tools/make_skeleton_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

tools/monster_src/skeleton/design.png(PixelLab create_image_pro_flash, 1스테이지 검사 디자인을 스타일 기준으로 씀)를
96x96 캔버스 (24, 32)에 둔 base96.png에서 pixminimax로 만든 프레임(<동작>/<번호>.png, 0번은 입력 그대로)을 고른다.
- walk: 0~7번(8번은 0번과 같다)
- attack: 들어 올리는 1~4번, 내려베는 5번, 돌아오는 6~7번. 5번의 흰 별빛과 5~7번의 주황 불티는 지운다. 칼끝의 분홍 궤적은 남긴다.
- death: 뼈가 무너져 흩어지는 1~8번
그림은 서쪽을 본다. 게임에서 2배로 그린다.
"""
import os

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TOOLS, 'monster_src', 'skeleton')
OUT = os.path.join(TOOLS, '..', 'assets', 'monster')
FRAME = 96
PICKS = {'walk': range(0, 8), 'attack': range(1, 8), 'death': range(1, 9)}


def is_spark(r, g, b):
    """별빛과 불티의 주황, 노랑, 흰색. 뼈의 가장 밝은 색(244, 237, 215)보다 희거나 주황으로 쏠린 색이다."""
    return (r > 140 and r - b > 95 and r > g) or min(r, g, b) > 248


def load(name, index):
    frame = Image.open(os.path.join(SRC, name, f'{index}.png')).convert('RGBA')
    if name == 'attack' and index in (5, 6, 7):
        px = frame.load()
        for y in range(FRAME):
            for x in range(FRAME):
                r, g, b, a = px[x, y]
                if a and is_spark(r, g, b):
                    px[x, y] = (0, 0, 0, 0)
    return frame


def main():
    for name, picks in PICKS.items():
        strip = Image.new('RGBA', (FRAME * len(picks), FRAME), (0, 0, 0, 0))
        for i, index in enumerate(picks):
            strip.alpha_composite(load(name, index), (i * FRAME, 0))
        strip.save(os.path.join(OUT, f'skeleton_{name}.png'))
        print(name, len(picks), 'frames')


if __name__ == '__main__':
    main()

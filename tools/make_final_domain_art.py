"""최후의 결전 배경(assets/bg/abyss_boss_domain.png)을 만든다.

실행: python tools/make_final_domain_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

원본은 tools/map_src/stage3/domain에 있다.
- domain_src.png: 사용자가 준 640x360 결전 배경(붉은 일식 아래 칼이 꽂힌 폐허). 바닥은 심연의 옥좌(abyss_boss.png)와 같다.
- brazier_left_0.png, brazier_right_0.png: 옥좌방의 두 화로 자리(config.ABYSS_BOSS_BRAZIERS)가 들어간 256x256 창에
  PixelLab inpaint_image로 꺼진 돌 화로를 그려 넣은 것. 옥좌방에서 결전 배경으로 바뀌는 순간 화로에 불이 붙으므로 같은 자리에 화로가 있어야 한다.
인페인트한 사각형만 원본에 옮겨 붙인다.
"""
import os

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TOOLS, 'map_src', 'stage3', 'domain')
OUT = os.path.join(TOOLS, '..', 'assets', 'bg', 'abyss_boss_domain.png')
# (인페인트 결과, 창의 왼쪽 위, 창 안에서 다시 그린 사각형(x, y, w, h))
PATCHES = (
    ('brazier_left_0.png', (0, 104), (58, 160, 52, 60)),
    ('brazier_right_0.png', (384, 104), (146, 160, 52, 60)),
)


def main():
    image = Image.open(os.path.join(SRC, 'domain_src.png')).convert('RGBA')
    for name, (wx, wy), (x, y, w, h) in PATCHES:
        patch = Image.open(os.path.join(SRC, name)).convert('RGBA').crop((x, y, x + w, y + h))
        image.paste(patch, (wx + x, wy + y))
    image.save(OUT)
    print('saved', OUT)


if __name__ == '__main__':
    main()

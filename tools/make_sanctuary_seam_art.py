"""스테이지 2 균열의 방과 그 오른쪽 무너진 회랑 그림을 assets/bg에 만든다. 두 그림의 경계가 이어지게 고친다.

실행: python tools/make_sanctuary_seam_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

- boss_640.png: 사용자가 준 균열의 방 그림(boss_room.png)을 640x360으로 줄인 원래 게임 그림
- exit_pixellab.png: 균열의 방 그림을 참고로 PixelLab create_image_pro에서 새로 그린 무너진 회랑. 왼쪽 끝이 균열의 방의 벽과 바닥, 붉은 기둥을 잇는다.
- seam_top.png, seam_bottom.png: 두 그림을 붙였을 때 맞닿는 곳에 붉은 기둥이 겹쳐 보여, 경계를 가운데 둔 256x256 창 두 개(위 0~256줄, 아래 104~360줄)를
  PixelLab inpaint로 기둥 하나로 합친 결과. 위 창을 먼저 고치고 그 위에 아래 창을 고쳤으므로 같은 순서로 덮는다.
  창의 왼쪽 반은 균열의 방 오른쪽 끝, 오른쪽 반은 무너진 회랑 왼쪽 끝에 덮는다.
"""
import os

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TOOLS, 'map_src', 'stage2', 'sanctuary')
BG = os.path.join(TOOLS, '..', 'assets', 'bg')
SEAM_W = 128


def load(name):
    return Image.open(os.path.join(SRC, name)).convert('RGBA')


def main():
    hall = load('boss_640.png')
    exit_ = load('exit_pixellab.png')
    for name, top in (('seam_top.png', 0), ('seam_bottom.png', 104)):
        window = load(name)
        hall.paste(window.crop((0, 0, SEAM_W, window.height)), (hall.width - SEAM_W, top))
        exit_.paste(window.crop((SEAM_W, 0, window.width, window.height)), (0, top))
    hall.save(os.path.join(BG, 'witch_sanctuary_boss.png'))
    exit_.save(os.path.join(BG, 'witch_sanctuary_exit.png'))


if __name__ == '__main__':
    main()

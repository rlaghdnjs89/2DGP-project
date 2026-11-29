"""스테이지 2 결계 미궁(maze_route.py)의 맵을 assets/bg에 만든다.

실행: python tools/make_maze_map_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

모든 그림은 640x360이고 게임에서 2배로 그린다. 바닥선(위에서 300줄)이 GROUND_TOP과 맞는다.
- 신사 회랑의 문과 내려가는 계단은 기존 회랑 그림(witch_sanctuary_corridor.png)의 가운데 창을 PixelLab inpaint로 바꾼 256x256 창을 덮어 만든다.
  창 바깥은 그대로라 회랑 칸끼리 이어 붙여도 이음매가 같다.
- 깊은 회랑(passage)도 PixelLab으로 그린 바탕에 같은 방법으로 문과 내려가는 계단을 넣는다.
- 창고, 지하 묘실, 봉인의 방은 PixelLab create_image_pro 그림을 그대로 쓴다.
"""
import os

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(TOOLS, '..')
MAZE = os.path.join(TOOLS, 'map_src', 'stage2', 'maze')
BG = os.path.join(ROOT, 'assets', 'bg')
# 회랑과 깊은 회랑에서 문이나 계단 창을 덮는 왼쪽 위 자리(그림 px)
CORRIDOR_WINDOW = (192, 104)
PASSAGE_WINDOW = (70, 104)


def load(folder, name):
    return Image.open(os.path.join(folder, name)).convert('RGBA')


def save(image, name):
    image.save(os.path.join(BG, name))


def with_window(base, window, xy):
    out = base.copy()
    out.paste(window, xy)
    return out


def main():
    corridor = load(BG, 'witch_sanctuary_corridor.png')
    save(with_window(corridor, load(MAZE, 'corridor_door_win.png'), CORRIDOR_WINDOW), 'maze_corridor_door.png')
    save(with_window(corridor, load(MAZE, 'corridor_stairs_down_win.png'), CORRIDOR_WINDOW), 'maze_corridor_stairs.png')
    passage = load(MAZE, 'passage.png')
    save(passage, 'maze_passage.png')
    save(with_window(passage, load(MAZE, 'passage_door_win.png'), PASSAGE_WINDOW), 'maze_passage_door.png')
    save(with_window(passage, load(MAZE, 'passage_stairs_down_win.png'), PASSAGE_WINDOW), 'maze_passage_stairs.png')
    for name in ('storeroom', 'crypt', 'sanctum'):
        save(load(MAZE, f'{name}.png'), f'maze_{name}.png')


if __name__ == '__main__':
    main()

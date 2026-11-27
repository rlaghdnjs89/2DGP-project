"""플레이어 그림의 금빛 실루엣을 만든다. 스테이지 1 보스에게서 빛을 흡수해 몸이 빛날 때 몸 뒤와 위에 겹쳐 그린다.

실행: python tools/make_player_glow.py  (Pillow 필요, 게임 실행에는 필요 없다)
assets/player/<스테이지>/<애니메이션>_glow.png 를 만든다. 빛나는 동안 플레이어는 charge 동작만 하므로 charge만 만든다.
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGES = ('stage1', 'stage2', 'stage3')
ANIMATIONS = ('charge',)
GLOW_COLOR = (255, 208, 80)


def main():
    for stage in STAGES:
        for name in ANIMATIONS:
            src = Image.open(os.path.join(ROOT, 'assets', 'player', stage, f'{name}.png')).convert('RGBA')
            glow = Image.new('RGBA', src.size, GLOW_COLOR + (0,))
            glow.putalpha(src.getchannel('A'))
            glow.save(os.path.join(ROOT, 'assets', 'player', stage, f'{name}_glow.png'))
            print(f'{stage}/{name}_glow.png')


if __name__ == '__main__':
    main()

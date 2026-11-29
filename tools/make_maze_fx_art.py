"""스테이지 2 결계 미궁의 정령, 보물상자, 결계, 해골 흙먼지, 청록·진홍 포털 시트를 assets/fx에 만든다.

실행: python tools/make_maze_fx_art.py  (Pillow와 Node.js, 프로젝트 옆 C:/BladeShift/pixelfx 저장소가 필요하다. 게임 실행에는 필요 없다)

tools/render_maze_fx.mjs가 렌더링한 시트의 빈 여백을 잘라 다시 늘어놓는다. 여백을 두고 렌더링한 시트는 가장자리를 흐린다.
"""
import os
import subprocess
import tempfile

from make_season_fx_art import trim

TOOLS = os.path.dirname(os.path.abspath(__file__))
# 여백 없이 렌더링해 가장자리가 이미 깨끗한 시트
NO_FADE = ('maze-wisp', 'maze-chest', 'maze-skeleton-rise', 'rift-portal-burst-guide', 'rift-portal-burst-blood')


def main():
    with tempfile.TemporaryDirectory() as out:
        subprocess.run(['node', os.path.join(TOOLS, 'render_maze_fx.mjs'), out], check=True)
        for file in sorted(os.listdir(out)):
            if file.endswith('.json'):
                name = file[:-5]
                trim(out, name, fade=name not in NO_FADE)


if __name__ == '__main__':
    main()

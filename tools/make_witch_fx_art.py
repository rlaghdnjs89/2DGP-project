"""스테이지 2 보스(균열의 마녀)의 기술 그림을 만든다.

실행: python tools/make_witch_fx_art.py  (Pillow와 Node.js, 프로젝트 옆 C:/BladeShift/pixelfx 저장소가 필요하다. 게임 실행에는 필요 없다)

- tools/render_witch_fx.mjs가 렌더링한 보랏빛 여우불과 여우불 덩이, 여우 소환진, 여우불 기둥, 여우불 폭발 시트의 빈 여백을 잘라 assets/fx에 넣는다.
- assets/monster/talisman.png: 마녀가 던지는 붉은 부적. 펄럭이며 도는 4프레임(14x14)을 직접 찍는다.
"""
import os
import subprocess
import sys
import tempfile

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from make_season_fx_art import trim  # noqa: E402

ASSETS = os.path.join(TOOLS, '..', 'assets')
PAPER = (196, 44, 52)
PAPER_DARK = (122, 22, 34)
PAPER_LIGHT = (236, 96, 92)
INK = (28, 12, 20)
GOLD = (255, 214, 120)
TALISMAN = 14


def talisman_frame(width):
    """width(1~8)는 돌며 보이는 종이의 폭이다. 세로 10칸짜리 부적을 가운데에 세운다."""
    img = Image.new('RGBA', (TALISMAN, TALISMAN))
    px = img.load()
    left = (TALISMAN - width) // 2
    top = 2
    for y in range(top, top + 10):
        for x in range(left, left + width):
            edge = x in (left, left + width - 1) or y in (top, top + 9)
            px[x, y] = (*(PAPER_DARK if edge else PAPER), 255)
        if width >= 4:
            px[left + 1, y] = (*PAPER_LIGHT, 255)
    # 먹으로 쓴 글씨와 금빛 봉인 점
    mid = left + width // 2
    if width >= 3:
        for y in (top + 2, top + 3, top + 5, top + 6, top + 7):
            px[mid, y] = (*INK, 255)
        if width >= 5:
            px[mid - 1, top + 3] = (*INK, 255)
            px[mid + 1, top + 6] = (*INK, 255)
        px[mid, top + 8] = (*GOLD, 255)
    return img


def talisman():
    frames = [talisman_frame(w) for w in (8, 6, 2, 6)]
    out = Image.new('RGBA', (TALISMAN * len(frames), TALISMAN))
    for i, frame in enumerate(frames):
        out.paste(frame, (i * TALISMAN, 0))
    out.save(os.path.join(ASSETS, 'monster', 'talisman.png'))


def main():
    with tempfile.TemporaryDirectory() as out:
        subprocess.run(['node', os.path.join(TOOLS, 'render_witch_fx.mjs'), out], check=True)
        for file in sorted(os.listdir(out)):
            if file.endswith('.json'):
                trim(out, file[:-5], fade=file.startswith(('foxfire.', 'foxfire-ball.')))
    talisman()


if __name__ == '__main__':
    main()

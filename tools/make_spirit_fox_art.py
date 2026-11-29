"""스테이지 2 보스(균열의 마녀)가 불러내는 여우 정령 스트립을 만든다.

실행: python tools/make_spirit_fox_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

tools/monster_src/spirit_fox/ 의 만든 과정:
- design.png: create_image_pro_flash 80x56 (seed 42). 보스 꼬리 한 조각(fox_boss/base256의 150~214, 120~170)을 style_image로 넣어
  꼬리와 같은 남보라 털에 꼬리 끝 보랏빛 여우불을 얹었다. candidates/design_seed7.png는 얼굴이 뭉개져 고르지 않은 시안이다.
- base128.png: design을 128x96 캔버스에 발이 아래에서 4칸 위에 오도록 올린 것.
- run/: animate_image_pixminimax 8프레임, 처음과 끝을 base128로 고정한 달리기 반복 (seed 3). 0~7번이 한 바퀴다.
- pounce/: base128에서 시작해 웅크렸다가 입을 벌리고 앞으로 덮치고 내려앉는 8프레임 (seed 9). 2~5번 발밑의 흰 먼지는 지운다.
"""
import os
import sys

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from make_art import dissolve, save, strip  # noqa: E402

SRC = os.path.join(TOOLS, 'monster_src', 'spirit_fox')


def load(*parts):
    return Image.open(os.path.join(SRC, *parts)).convert('RGBA')


def keep_body(img):
    """몸에 붙지 않은 덩어리 중 보랏빛이 없는 먼지는 지운다."""
    px = img.load()
    w, h = img.size
    seen = set()
    blobs = []
    for sy in range(h):
        for sx in range(w):
            if not px[sx, sy][3] or (sx, sy) in seen:
                continue
            blob, stack = [], [(sx, sy)]
            seen.add((sx, sy))
            while stack:
                x, y = stack.pop()
                blob.append((x, y))
                for nx in (x - 1, x, x + 1):
                    for ny in (y - 1, y, y + 1):
                        if 0 <= nx < w and 0 <= ny < h and px[nx, ny][3] and (nx, ny) not in seen:
                            seen.add((nx, ny))
                            stack.append((nx, ny))
            blobs.append(blob)
    body = max(blobs, key=len)
    for blob in blobs:
        violet = sum(1 for x, y in blob if px[x, y][2] > px[x, y][0] + 20)
        if blob is not body and violet < len(blob) // 2:
            for x, y in blob:
                px[x, y] = (0, 0, 0, 0)
    return img


def main():
    run = [keep_body(load('run', f'{i}.png')) for i in range(8)]
    pounce = [keep_body(load('pounce', f'{i}.png')) for i in range(1, 9)]
    death = [dissolve(run[0], amount, 71 + i, (200, 150, 255), 4 + i * 6) for i, amount in enumerate((0.15, 0.35, 0.55, 0.75, 0.9))]
    save(strip(run), 'monster/spirit_fox_run.png')
    save(strip(pounce), 'monster/spirit_fox_pounce.png')
    save(strip(death), 'monster/spirit_fox_death.png')
    print('frame', run[0].size)


if __name__ == '__main__':
    main()

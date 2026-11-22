"""진화의 허수아비 그림을 게임용 시트로 만든다.

실행: python tools/make_scarecrow_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

tools/map_src/scarecrow/design.png 는 create_image_pro 결과, idle_0~8 은 그것을 처음과 끝 프레임으로 준
animate_image_pixminimax 결과 그대로다. 6, 7번은 머리에서 붉은 폭발이 터지는 프레임이라 버리고, 8번은 0번과 같아 버린다.
"""
import os

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TOOLS, 'map_src', 'scarecrow')
OUT = os.path.join(TOOLS, '..', 'assets', 'map', 'scarecrow.png')
FRAMES = range(6)


def main():
    frames = [Image.open(os.path.join(SRC, f'idle_{i}.png')).convert('RGBA') for i in FRAMES]
    w, h = frames[0].size
    # 기둥 끝이 캔버스 바닥보다 떠 있어 게임에서 지면 위에 뜨므로 모든 프레임을 같은 만큼 내린다.
    drop = h - max(frame.getbbox()[3] for frame in frames)
    sheet = Image.new('RGBA', (w * len(frames), h))
    for i, frame in enumerate(frames):
        sheet.paste(frame, (i * w, drop))
    sheet.save(OUT)


if __name__ == '__main__':
    main()

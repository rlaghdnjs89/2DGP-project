"""PixelLab으로 만든 스테이지 2 중간 보스(빗자루 마녀) 애니메이션을 게임용 스트립으로 나눈다.

실행: python tools/make_broom_witch_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

tools/monster_src/broom_witch/ 의 만든 과정:
- user_design.png: 사용자가 준 초록 배경 디자인. 원본 픽셀 한 칸이 7.68px인 픽셀아트다.
- grid_sample.py: 그 격자대로 칸 중앙의 색을 뽑아 117x91 원래 해상도로 되돌린다(user_native.png).
- face_native.py: 원본보다 가는 안경테, 눈, 입을 한 칸씩 다시 찍는다(base_native.png). base128_v2.png는 128x128 캔버스에 올린 것.
- anim/fly_v2_*.png: animate_image_pixminimax 8프레임, 처음과 끝을 base128_v2로 고정한 비행 반복 (seed 101). 0번은 입력 프레임.
- anim/cast_v2_*.png: 같은 방식의 시전 (seed 404). 1: 손가락 들기, 2-4: 얼굴 옆으로 모으기, 5-7: 앞으로 찌르기, 8: 복귀.
- paste_face.py: 생성기가 프레임마다 바꾼 얼굴을 베이스 얼굴로 되돌린 *_face.png를 만든다. 1-7번은 이 파일을 쓴다.

격파 뒤 도망 연출(flee/):
- user_flee.png: 사용자가 준 겁먹은 마녀 그림. prep.py로 배경을 지워 user_flee_on_white.png를 만든다.
- pixelart_pf.png: 그것을 image_to_pixelart_pro_flash로 바꾼 121x88. 흰 배경을 지운 body_keyed.png에
  face_fix.py로 뭉개진 얼굴(소용돌이 렌즈, 뜬 눈, 비명 입)을 다시 찍어 body_face.png, 128 캔버스에 올린 panic128.png.
- anim/flee_s77_*.png: panic128을 처음과 끝으로 고정한 겁먹은 비행 반복 (seed 77). paste_panic_face.py로 얼굴을 되돌린 *_face.png를 쓴다.
- anim/pcast_s61_*.png: panic128에서 시작해 모자에서 손을 떼고 손가락으로 앞을 찌르는 시전 (seed 61, 모자가 날아가지 않게 다시 뽑은 것).
  4-5는 노란 반짝이가 붙어 빼고, 남은 프레임의 작은 반짝이는 떨어진 작은 조각으로 지운다.
- portrait/calm_s3.png, panic_s7.png: 표정 클로즈업용 96x96 얼굴. panic은 원본 머리 부분을 style_image로, calm은 panic을 고쳐 만들었다.
- portrait/shock_s29_*.png: calm에서 panic으로 바뀌는 8프레임 (seed 29). 0: 여유, 2-3: 눈이 커짐, 4-5: 굳음, 6: 손을 듦, 7-8: 비명.
- portrait/laugh_s7.png: 등장 연출용 웃는 얼굴. calm_s3을 edit_image_pro_flash로 고개를 젖히고 손등을 입가에 댄 웃음으로 바꾼 것 (seed 7, 21번은 안 씀).
- portrait/grin_s31_*.png: calm에서 laugh로 바뀌는 8프레임 (seed 31). 0: 여유, 1-3: 입꼬리가 올라감, 4: 윙크, 5-6: 손으로 가리고 킥킥, 7-8: 폭소.
- portrait/laughloop_s47_*.png: laugh를 처음과 끝으로 고정해 어깨를 들썩이며 웃는 반복 (seed 47). 0과 8은 입력 프레임이라 1-7만 쓴다.
"""
import os
import sys

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, 'monster_src', 'broom_witch'))
from key_user import keep_big  # noqa: E402
from make_art import save, strip, tint_all  # noqa: E402

SRC = os.path.join(TOOLS, 'monster_src', 'broom_witch', 'anim')
FLEE = os.path.join(TOOLS, 'monster_src', 'broom_witch', 'flee')
# 128x128 생성 캔버스에서 위 6px부터 게임 프레임(128x112)을 잘라 낸다. midboss.BROOM_FRAME_W와 같아야 한다.
FRAME_W, FRAME_H, TOP = 128, 112, 6

# 도망 시전 스트립. 0-3은 찌르기 전, 4-6은 찌른 채 되풀이한다(midboss.CAST_FIRE_FRAME, CAST_HOLD_FRAMES).
PANIC_CAST_FRAMES = (0, 1, 2, 3, 6, 7, 8)
# 이보다 작은 떨어진 조각은 생성기가 붙인 반짝이다. 모자 끝 방울(약 20px)은 남는다.
SPARK_MAX = 15
SPARK_TOP = 75
SPARK_LEFT = 70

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


def load_panic(i):
    name = 'flee_s77_0.png' if i == 0 else f'flee_s77_{i}_face.png'
    return Image.open(os.path.join(FLEE, 'anim', name)).convert('RGBA').crop((0, TOP, FRAME_W, TOP + FRAME_H))


def load_panic_cast(i):
    frame = Image.open(os.path.join(FLEE, 'anim', f'pcast_s61_{i}.png')).convert('RGBA')
    # 빗자루 솔에 붙어 나온 반짝이. 솔(SPARK_LEFT 오른쪽, SPARK_TOP 아래)에는 밝은 색이 없다.
    px = frame.load()
    for y in range(SPARK_TOP, frame.height):
        for x in range(SPARK_LEFT, frame.width):
            r, g, b, a = px[x, y]
            if a and r > 200:
                px[x, y] = (0, 0, 0, 0)
    keep_big(frame, SPARK_MAX)
    return frame.crop((0, TOP, FRAME_W, TOP + FRAME_H))


def save_with_flash(frames, path):
    save(strip(frames), f'{path}.png')
    save(strip([tint_all(frame, (255, 255, 255)) for frame in frames]), f'{path}_flash.png')


def make_face_band():
    """표정 클로즈업 뒤에 까는 띠. 가로로 늘려 그리므로 세로 무늬만 있다. 위아래 보라 테두리 사이를 어둡게 채운다."""
    band = Image.new('RGBA', (4, 100))
    edge = [(170, 90, 230), (120, 60, 180), (60, 30, 90)]
    for y in range(100):
        d = min(y, 99 - y)
        color = edge[d] if d < len(edge) else (22, 14, 34)
        for x in range(4):
            band.putpixel((x, y), color + (255,))
    save(band, 'monster/broom_face_band.png')


def main():
    for name, sheet, idx in STRIPS:
        frames = [load(sheet, i) for i in idx]
        save(strip(frames), f'monster/broom_{name}.png')
        save(strip([tint_all(frame, (255, 255, 255)) for frame in frames]), f'monster/broom_{name}_flash.png')
        print(name, len(frames))
    # 0과 8은 같은 입력 프레임이라 8은 뺀다.
    save_with_flash([load_panic(i) for i in range(8)], 'monster/broom_panic')
    save_with_flash([load_panic_cast(i) for i in PANIC_CAST_FRAMES], 'monster/broom_panic_cast')
    faces = [Image.open(os.path.join(FLEE, 'portrait', f'shock_s29_{i}.png')).convert('RGBA') for i in range(9)]
    save_with_flash(faces, 'monster/broom_face')
    # 등장 연출의 웃는 얼굴. 0-8은 바뀌는 과정, 9-15는 되풀이하는 웃음이다(midboss.LAUGH_FRAMES).
    laugh = [os.path.join(FLEE, 'portrait', f'grin_s31_{i}.png') for i in range(9)]
    laugh += [os.path.join(FLEE, 'portrait', f'laughloop_s47_{i}.png') for i in range(1, 8)]
    save(strip([Image.open(path).convert('RGBA') for path in laugh]), 'monster/broom_laugh.png')
    make_face_band()


if __name__ == '__main__':
    main()

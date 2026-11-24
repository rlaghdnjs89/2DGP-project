"""PixelLab으로 만든 스테이지 3 보스(심연의 집행자, 검붉은 갑옷 사무라이) 애니메이션을 게임용 스트립으로 나눈다.

실행: python tools/make_exec_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

tools/monster_src/boss3/ 의 만든 과정:
- concept.png: 사용자가 준 초록 배경 원화. key_concept.py로 배경과 워터마크를 지우고 252x142로 줄여 style_image로 넣었다.
- design_a_proflash.png: create_image_pro_flash 256x148. darken_red.py로 빨강을 검붉게(명도 0.62배),
  longer_horns.py로 투구 뿔을 6~7px 늘린 design_a_darkred_horn.png를 사용자가 확정했다. base256.png는 256x256 캔버스에 올린 것.
- idle/, walk/: animate_image_pixminimax 8프레임, 처음과 끝을 base256으로 고정한 반복 (seed 11, 12). 8번은 0번과 같다.
- windup/: base256에서 대검을 오른 어깨 뒤로 젖힌다 (seed 13). 2-3은 붉은 잔상이 몸을 덮어 버리고 5-8의 멈춘 자세를 쓴다.
- low/, high/, throw/: windup 8번에서 시작한 하단 쓸기, 머리 높이 가로 베기, 대검 던지기 (seed 21, 22, 23).
  휘두르는 중간 프레임은 잔상과 흰 충격파가 몸을 덮어 쓰지 않는다. 휘두르기는 0.12초라 첫 프레임이 거의 전부 보인다.
- recover/, groggy/: base256에서 숨 고르기, 한쪽 무릎 꿇기 (seed 14, 15). 자세가 잡힌 5-8을 쓴다.
- 던지는 대검(exec_sword)은 high 6, 7번 프레임에서 손 앞의 칼날만 잘라 낸다.
"""
import os
import sys

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from make_art import dissolve, save, strip, tint_all  # noqa: E402

SRC = os.path.join(TOOLS, 'monster_src', 'boss3')
# 256 캔버스에서 몸통(판정 상자) 가운데의 x. 게임의 boss.x가 이 세로줄이다.
BODY_X = 150
# 발바닥 행. 아래로 3줄은 비어 있다.
FEET_Y = 253
PICKS = {
    'idle': range(8),
    'walk': range(8),
    'windup': (5, 6, 7, 8),
    'low': (5, 6),
    'high': (5, 6, 7),
    'throw': (6, 7),
    'recover': (5, 6, 7, 8),
    'groggy': (5, 6, 7, 8),
}
# 칼을 휘두른 프레임에 남은 흰 충격파 조각
WHITE_CLEAN = ('low', 'high')
SWORD_BOX = (1, 75, 96, 155)
DEATH_TINTS = ((0.15, (230, 120, 120)), (0.3, (200, 60, 70)), (0.5, (150, 30, 45)), (0.7, (100, 20, 30)), (0.88, (60, 10, 20)))


def load(*parts):
    return Image.open(os.path.join(SRC, *parts)).convert('RGBA')


def clean_white(img):
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a and min(r, g, b) > 200:
                px[x, y] = (0, 0, 0, 0)
    return img


def death_frames(body):
    """하얗게 번쩍인 뒤 검붉은 조각으로 흩어진다."""
    frames = [tint_all(body, (255, 235, 235))]
    for i, (amount, tint) in enumerate(DEATH_TINTS):
        frames.append(dissolve(body, amount, 91 + i, tint, 6 + i * 8))
    return frames


def main():
    strips = {}
    for name, picks in PICKS.items():
        frames = [load(name, f'{i}.png') for i in picks]
        if name in WHITE_CLEAN:
            frames = [clean_white(f) for f in frames]
        strips[name] = frames
    box = None
    for frames in strips.values():
        for f in frames:
            b = f.getbbox()
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    # 몸통이 프레임 가운데에 오도록 좌우를 같은 폭으로 자른다. 아래는 캔버스 끝까지 둔다.
    half = max(BODY_X - box[0], box[2] - BODY_X)
    crop = (BODY_X - half, box[1], BODY_X + half, 256)

    def cut(img):
        out = Image.new('RGBA', (crop[2] - crop[0], crop[3] - crop[1]))
        out.alpha_composite(img.crop((max(0, crop[0]), crop[1], min(img.width, crop[2]), crop[3])), (max(0, -crop[0]), 0))
        return out
    for name, frames in strips.items():
        frames = [cut(f) for f in frames]
        save(strip(frames), f'monster/exec_{name}.png')
        save(strip([tint_all(f, (255, 255, 255)) for f in frames]), f'monster/exec_{name}_flash.png')
    save(strip(death_frames(cut(load('base256.png')))), 'monster/exec_death.png')
    save(strip([load('high', f'{i}.png').crop(SWORD_BOX) for i in (6, 7)]), 'monster/exec_sword.png')
    w, h = crop[2] - crop[0], crop[3] - crop[1]
    feet = FEET_Y - crop[1]
    print('frame', w, h, 'feet row from top', feet, 'center above feet (native)', feet - h / 2,
          'sword frame', SWORD_BOX[2] - SWORD_BOX[0])


if __name__ == '__main__':
    main()

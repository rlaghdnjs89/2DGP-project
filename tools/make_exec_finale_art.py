"""스테이지 3 보스(심연의 집행자) 처치 연출 그림을 assets/monster에 만든다.

실행: python tools/make_exec_finale_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

원본은 tools/monster_src/boss3/finale에 있다(256x256 캔버스, 발은 y 248, 몸 가운데는 x 128, 왼쪽을 본다).
- dive256.png: PixelLab edit_image_pro_flash로 펀치 자세를 공중에서 왼쪽 아래로 주먹을 내리꽂는 자세로 바꾼 것.
- cut_arm.py: 공중 자세(dive)와 펀치 자세(punch)에서 앞팔을 어깨에서 잘라 팔 없는 몸(*_body)과 잘린 팔(*_arm)로 나눈다.
- raw/fall_*.png: 팔 없는 펀치 자세(punch_body)에서 뒤로 쓰러져 눕는 pixminimax 동작. 피를 뿜는 1~3번은 뺀다.
- raw/lunge2_*.png: 팔 없는 펀치 자세에서 남은 팔을 앞으로 내지르며 낮게 달려드는 pixminimax 동작.

다른 집행자 그림(298x208)보다 위로 솟는 망토가 잘리지 않게 298x256 칸에 그린다. 원본 x에 21을 더하면 칸의 x다.
몸통 가르기는 달려드는 마지막 프레임을 비스듬한 베기선 위아래로 나눠 exec_fin_upper/lower로 쓴다.
"""
import os

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TOOLS, 'monster_src', 'boss3', 'finale')
OUT = os.path.join(TOOLS, '..', 'assets', 'monster')
FRAME_W = 298
FRAME_H = 256
SHIFT_X = (FRAME_W - 256) // 2
FALL_FRAMES = (4, 5, 6, 8)
LUNGE_FRAMES = (0, 1, 2, 3)
# 몸통을 가르는 베기선(칸 좌표). 왼쪽 위에서 오른쪽 아래로 조금 기운다.
CUT_LINE = ((60, 176), (250, 196))
# 갈린 면의 피 색(면에서 안쪽으로 한 줄씩)
CUT_BLOOD = ((220, 34, 38), (150, 14, 24))
CUT_EDGE = len(CUT_BLOOD)


def place(image):
    frame = Image.new('RGBA', (FRAME_W, FRAME_H), (0, 0, 0, 0))
    frame.alpha_composite(image.convert('RGBA'), (SHIFT_X, 0))
    return frame


def save_strip(name, frames):
    strip = Image.new('RGBA', (FRAME_W * len(frames), FRAME_H), (0, 0, 0, 0))
    for i, frame in enumerate(frames):
        strip.alpha_composite(frame, (i * FRAME_W, 0))
    strip.save(os.path.join(OUT, f'{name}.png'))
    print(name, len(frames), 'frames')


def split_by_line(frame):
    """frame을 CUT_LINE 위(윗몸)와 아래(아랫몸)로 나누고, 갈린 면에서 CUT_EDGE 픽셀 안쪽을 피 색으로 칠한다."""
    (x0, y0), (x1, y1) = CUT_LINE
    upper = frame.copy()
    lower = frame.copy()
    up, lp = upper.load(), lower.load()
    for y in range(FRAME_H):
        for x in range(FRAME_W):
            depth = y - (y0 + (y1 - y0) * (x - x0) / (x1 - x0))
            if depth < 0:
                lp[x, y] = (0, 0, 0, 0)
                if up[x, y][3] and depth > -CUT_EDGE:
                    up[x, y] = CUT_BLOOD[int(-depth)] + (255,)
            else:
                up[x, y] = (0, 0, 0, 0)
                if lp[x, y][3] and depth < CUT_EDGE:
                    lp[x, y] = CUT_BLOOD[int(depth)] + (255,)
    return upper, lower


def main():
    save_strip('exec_fin_dive', [place(Image.open(os.path.join(SRC, 'dive256.png')))])
    save_strip('exec_fin_divebody', [place(Image.open(os.path.join(SRC, 'dive_body.png')))])
    arm = place(Image.open(os.path.join(SRC, 'dive_arm.png')))
    box = arm.getbbox()
    arm.crop(box).save(os.path.join(OUT, 'exec_fin_arm.png'))
    # 잘린 팔이 처음 놓이는 자리. boss.py의 EXEC_FIN_ARM_CENTER에 쓴다.
    print('arm center in frame', ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), 'size', (box[2] - box[0], box[3] - box[1]))
    save_strip('exec_fin_fall', [place(Image.open(os.path.join(SRC, 'raw', f'fall_{i}.png'))) for i in FALL_FRAMES])
    lunge = [place(Image.open(os.path.join(SRC, 'raw', f'lunge2_{i}.png'))) for i in LUNGE_FRAMES]
    save_strip('exec_fin_lunge', lunge)
    upper, lower = split_by_line(lunge[-1])
    upper.save(os.path.join(OUT, 'exec_fin_upper.png'))
    lower.save(os.path.join(OUT, 'exec_fin_lower.png'))
    print('upper', upper.getbbox(), 'lower', lower.getbbox())


if __name__ == '__main__':
    main()

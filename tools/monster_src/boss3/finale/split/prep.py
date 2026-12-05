"""tools/make_exec_finale_art.py가 만든 upper_cut, lower_cut으로 잘린 몸이 바닥에 떨어져 눕는 pixminimax 동작의 시작·끝 그림을 만든다(256 캔버스, 오른쪽을 보는 게임 속 방향).
시작: 서 있던 윗몸(베기선을 따라 미끄러진 자리)과 아랫몸. 끝: 쓰러진 몸(raw/fall_8)을 허리에서 나눈 두 조각."""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FINALE = os.path.join(HERE, '..')
# 298 칸을 256 칸으로 옮길 때 빼는 x
SHIFT_X = 21
# 윗몸이 베기선을 따라 미끄러진 거리(칸 px). 0.3초 * 90px/s / 1.5배
SLIDE = (-18, 2)
# 누운 몸(fall_8)을 나누는 허리선 x와, 두 조각을 옮겨 놓는 거리
WAIST_X = 127
UPPER_LIE_DX = -28
LEGS_LIE_DX = -12
CUT_BLOOD = ((220, 34, 38), (150, 14, 24))


def mirrored(name):
    im = Image.open(os.path.join(HERE, name)).convert('RGBA').transpose(Image.FLIP_LEFT_RIGHT)
    return im.crop((SHIFT_X, 0, SHIFT_X + 256, 256))


def shifted(im, dx, dy=0):
    out = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    out.alpha_composite(im, (max(0, dx), max(0, dy)), (max(0, -dx), max(0, -dy)))
    return out


def split_lying():
    body = Image.open(os.path.join(FINALE, 'raw', 'fall_8.png')).convert('RGBA')
    upper, legs = body.copy(), body.copy()
    up, lp = upper.load(), legs.load()
    for y in range(256):
        for x in range(256):
            if x >= WAIST_X:
                up[x, y] = (0, 0, 0, 0)
                depth = x - WAIST_X
                if lp[x, y][3] and depth < len(CUT_BLOOD):
                    lp[x, y] = CUT_BLOOD[depth] + (255,)
            else:
                lp[x, y] = (0, 0, 0, 0)
                depth = WAIST_X - 1 - x
                if up[x, y][3] and depth < len(CUT_BLOOD):
                    up[x, y] = CUT_BLOOD[depth] + (255,)
    return upper, legs


def main():
    upper_lie, legs_lie = split_lying()
    shifted(mirrored('upper_cut.png'), *SLIDE).save(os.path.join(HERE, 'upper_start.png'))
    shifted(upper_lie, UPPER_LIE_DX).save(os.path.join(HERE, 'upper_end.png'))
    mirrored('lower_cut.png').save(os.path.join(HERE, 'lower_start.png'))
    shifted(legs_lie, LEGS_LIE_DX).save(os.path.join(HERE, 'lower_end.png'))


if __name__ == '__main__':
    main()

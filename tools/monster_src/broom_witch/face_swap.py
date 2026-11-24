"""C 시안의 얼굴 픽셀을 B 포니테일 디자인(design_b_pony1)으로 옮긴다. 보라 머리는 은라벤더 단계로 바꾼다."""
import sys
from PIL import Image

DX, DY = 8, -2
X0, X1, Y0, Y1 = 34, 46, 36, 49  # C에서 가져올 범위(끝 미포함)
HAIR = {  # C의 보라 머리 -> B의 은라벤더 머리
    '221433': '4e446c', '331b4b': '665b87', '41235b': '8377a6', '4f2d6e': '9f94c1', '5f387d': 'c5bcde',
}
DARK = {'0e0e19', '080813', '111028', '0b0a1a', '0e0e1f', '141221', '161630', '181729', '1c141f', '19183a', '2b1f29', '382b36'}
HAT = {'42447b', '3e4174', '46487e', '3a3e71', '36396a', '323463', '2c2f5a', '22244a', '1e1f44', '262952', '1c1d3d', '292842'}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def main(base, face, dst):
    b = Image.open(base).convert('RGBA')
    c = Image.open(face).convert('RGBA')
    bp, cp = b.load(), c.load()
    for y in range(Y0, Y1):
        for x in range(X0, X1):
            r, g, bl, a = cp[x, y]
            if a == 0:
                continue
            h = '%02x%02x%02x' % (r, g, bl)
            if h in HAT:
                continue
            if h in HAIR:
                col = rgb(HAIR[h])
            elif h in DARK:
                col = rgb('0c0b0e')
            else:
                col = (r, g, bl, 255)
            bp[x + DX, y + DY] = col
    b.save(dst)


if __name__ == '__main__':
    main(*sys.argv[1:4])

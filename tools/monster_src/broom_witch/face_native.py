"""격자 샘플링(user_native.png)에서 원본보다 작아 사라진 얼굴 디테일을 원본을 보고 한 칸씩 다시 찍는다.
안경: 굵은 윗테(19행), 왼테 x38, 오른테 x42, 아랫테 23행, 다리는 20행 오른쪽. 눈: 어두운 홍채, 회청색, 흰 반사. 입: 25행 짧은 선."""
import sys
from PIL import Image

RIM, RIM2 = '15172b', '282940'
FIX = {
    # 안경 렌즈 안의 눈
    (39, 20): '3a3f55', (40, 20): '6f7d96', (41, 20): 'd2deee',
    (39, 21): 'efd5c6', (40, 21): '8a93a8', (41, 21): 'e8eef6',
    # 오른테, 아랫테, 아래 모서리
    (42, 20): RIM, (42, 21): RIM2, (42, 22): RIM2, (38, 22): RIM2,
    (39, 23): RIM2, (40, 23): RIM2, (41, 23): RIM2,
    # 입
    (38, 25): '9a6660', (39, 25): '3a2a33',
}


def main(src, dst):
    im = Image.open(src).convert('RGBA')
    for (x, y), h in FIX.items():
        im.putpixel((x, y), tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,))
    im.save(dst)


if __name__ == '__main__':
    main(*sys.argv[1:3])

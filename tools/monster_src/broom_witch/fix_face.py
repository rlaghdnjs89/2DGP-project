"""줄인 디자인(user_px.png)의 얼굴에 안경을 또렷하게 다시 그린다. 각 줄은 x=39부터, '.'는 원본 유지."""
import sys
from PIL import Image

PAL = {
    'O': '14121d',  # 안경테
    'o': '383454',  # 안경테 아래쪽(옅게)
    'S': 'f5c4af',  # 피부
    'E': '1f1f36',  # 눈동자 어두운 부분
    'B': '96c8e1',  # 눈동자 파랑
    'W': 'dcf0fa',  # 렌즈 반사
}
X0, Y0 = 39, 19
GRID = [
    '.OOOO.',  # 19 윗테
    'OWEBSO',  # 20
    'OSEBSO',  # 21
    '.oooo.',  # 22 아랫테
]


def main(src, dst):
    im = Image.open(src).convert('RGBA')
    p = im.load()
    for j, row in enumerate(GRID):
        for i, ch in enumerate(row):
            if ch != '.':
                h = PAL[ch]
                p[X0 + i, Y0 + j] = tuple(int(h[k:k + 2], 16) for k in (0, 2, 4)) + (255,)
    # 입: 벌린 점 대신 작은 선
    p[40, 25] = (125, 93, 85, 255)
    p[41, 25] = (147, 111, 101, 255)
    im.save(dst)


if __name__ == '__main__':
    main(*sys.argv[1:3])

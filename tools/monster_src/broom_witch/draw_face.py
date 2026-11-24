"""B 포니테일 디자인(design_b_pony1)의 얼굴을 손으로 다시 그린다. C 시안처럼 큰 눈, 흰 하이라이트, 짙은 속눈썹, 차분한 표정."""
import sys
from PIL import Image

PAL = {
    'O': '0c0b0e',  # 외곽선, 속눈썹
    'S': 'f7d7c9',  # 피부 밝은 면
    's': 'dd9a85',  # 피부 그늘
    'd': '836259',  # 피부 짙은 그늘, 입
    'P': 'eab0a6',  # 볼 홍조
    'W': 'fbf4f1',  # 눈 하이라이트
    'E': '2a2245',  # 눈동자 어두운 부분
    'e': '835aa7',  # 눈동자 보라
    'H': '8377a6',  # 머리카락
    'h': '9f94c1',  # 머리카락 밝은 면
    'k': '665b87',  # 머리카락 그늘
}
X0, Y0 = 41, 36
# '.'는 원본 픽셀을 그대로 둔다.
GRID = [
    '.kOSSShSh.',  # 36 앞머리 아래 이마
    '..OSOOOOH.',  # 37 윗 속눈썹
    '..OSEeWOH.',  # 38 바깥 속눈썹 꼬리
    '..OSEeeSs.',  # 39
    '.OSSEEeSs.',  # 40
    'OsSSSsSSs.',  # 41 코끝
    '.OSSSPSsH.',  # 42 볼 홍조
    '..OdSSSsd.',  # 43 입
    '...OSSSss.',  # 44
    '....OOOsd.',  # 45 턱
]


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def main(src, dst):
    im = Image.open(src).convert('RGBA')
    p = im.load()
    for j, row in enumerate(GRID):
        for i, ch in enumerate(row):
            if ch != '.':
                p[X0 + i, Y0 + j] = rgb(PAL[ch])
    im.save(dst)


if __name__ == '__main__':
    main(*sys.argv[1:3])

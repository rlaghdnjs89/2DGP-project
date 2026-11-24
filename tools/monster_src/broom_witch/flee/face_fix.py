"""PixelLab 변환(body_keyed.png)에서 하얗게 뭉개진 얼굴을 원본(user_flee.png)을 보고 한 칸씩 다시 찍는다(body_face.png).
왼쪽 렌즈는 금 간 소용돌이, 오른쪽 렌즈는 동그랗게 뜬 눈, 아래는 비명 지르는 입."""
from PIL import Image

RIM, SKIN, SHADE = '05050b', 'f7c6a9', 'e39c7b'
W, G, PUPIL = 'fefefe', '9b98b4', '1c1a2e'
MOUTH, TONGUE, TOOTH = '4e1615', 'bd4d4d', 'f4ecec'
ROWS = {
    # y: (시작 x, 색들) . 은 그대로 둔다
    19: (32, [None, RIM, RIM, RIM, RIM, None, None, None, RIM, RIM, RIM, RIM]),
    20: (32, [RIM, W, G, G, W, RIM, SKIN, RIM, W, W, W, W, RIM]),
    21: (32, [RIM, G, W, W, G, RIM, RIM, RIM, W, W, PUPIL, W, RIM]),
    22: (32, [RIM, G, W, G, G, RIM, SKIN, RIM, W, W, PUPIL, W, RIM]),
    23: (32, [RIM, W, G, G, W, RIM, SKIN, RIM, W, W, W, W, RIM]),
    24: (32, [None, RIM, RIM, RIM, RIM, SHADE, SKIN, SKIN, RIM, RIM, RIM, RIM, SKIN]),
    25: (32, [None, SHADE, SKIN, SKIN, SKIN, SKIN, MOUTH, TOOTH, MOUTH, MOUTH, TOOTH, MOUTH, SKIN]),
    26: (32, [None, None, SHADE, SKIN, SKIN, SKIN, MOUTH, MOUTH, TONGUE, TONGUE, MOUTH, MOUTH, SKIN]),
    27: (32, [None, None, None, SHADE, SKIN, SKIN, SKIN, MOUTH, TONGUE, TONGUE, MOUTH, SKIN, SHADE]),
    28: (32, [None, None, None, None, None, SHADE, SKIN, SKIN, SKIN, SKIN, SKIN, SHADE]),
}


def rgba(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def fix(im):
    for y, (x0, colors) in ROWS.items():
        for i, c in enumerate(colors):
            if c:
                im.putpixel((x0 + i, y), rgba(c))
    return im


if __name__ == '__main__':
    fix(Image.open('body_keyed.png').convert('RGBA')).save('body_face.png')

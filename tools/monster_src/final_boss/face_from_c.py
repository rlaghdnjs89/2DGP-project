"""후보 A(프롤로그 실루엣)의 얼굴을 후보 C처럼 만든다: 살구빛 피부를 C의 잿빛 피부로 바꾸고, 눈에 C처럼 보랏빛 눈동자 두 칸을 찍는다.
e1은 C를 참고 이미지로 준 PixelLab 편집(d_aface_ref_s11)에 눈만 찍은 것, e2는 원본 A에 피부색과 눈을 직접 바꾼 것이다."""
from PIL import Image

# C의 잿빛 피부(밝은 쪽, 그늘)와 눈(짙은 보라, 밝은 보라)
SKIN = {(230, 208, 204): (214, 210, 222), (156, 125, 129): (146, 138, 158), (177, 151, 153): (168, 160, 178)}
EYE_DARK = (110, 40, 190)
EYE_LIGHT = (180, 104, 250)


def paint(src, out, eye, recolor):
    im = Image.open(f'candidates/{src}').convert('RGBA')
    px = im.load()
    if recolor:
        for y in range(im.height):
            for x in range(im.width):
                r, g, b, a = px[x, y]
                if a and (r, g, b) in SKIN:
                    px[x, y] = SKIN[(r, g, b)] + (a,)
    (x0, y0) = eye
    px[x0, y0] = EYE_DARK + (255,)
    px[x0 + 1, y0] = EYE_LIGHT + (255,)
    im.save(f'candidates/{out}')


paint('d_aface_ref_s11.png', 'e1_aface_ref_eye.png', (66, 38), True)
paint('a_reveal_s11.png', 'e2_aface_pixel.png', (67, 38), True)

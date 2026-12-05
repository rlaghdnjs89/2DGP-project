"""최종 보스 기본형(design_192)을 pixminimax용 256 캔버스에 놓는다. 발은 y 248, 앞(왼쪽)으로 칼을 휘두를 자리를 남긴다."""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OFFSET = (40, 77)


def main():
    design = Image.open(os.path.join(HERE, '..', 'design_192.png')).convert('RGBA')
    base = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    base.alpha_composite(design, OFFSET)
    base.save(os.path.join(HERE, 'base256.png'))
    print('base bbox', base.getbbox())


if __name__ == '__main__':
    main()

"""도망 비행 반복(anim/flee_s77_*.png)에서 생성기가 조금씩 바꾼 얼굴을 panic128.png의 얼굴로 되돌린다(*_face.png).
얼굴 위치를 맞추는 방법은 ../paste_face.py와 같고, 비교할 머리 영역과 덮어쓸 얼굴 칸만 이 그림에 맞게 바꾼다."""
import glob
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paste_face  # noqa: E402

# body_face.png를 (3, 25)만큼 옮겨 panic128.png에 올렸으므로 face_fix.py의 얼굴 칸(32-44, 19-28)도 그만큼 옮긴다.
paste_face.HEAD = (22, 27, 80, 62)
paste_face.FACE = (35, 44, 48, 54)

base = Image.open(os.path.join(HERE, 'panic128.png')).convert('RGBA')
for i in range(1, 8):
    path = os.path.join(HERE, 'anim', f'flee_s77_{i}.png')
    frame = Image.open(path).convert('RGBA')
    print(i, paste_face.paste(base, frame))
    frame.save(path.replace('.png', '_face.png'))

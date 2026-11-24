"""사용자 3스테이지 보스 컨셉(concept.png) 초록 배경을 투명으로 바꾸고 워터마크/작은 파편을 지운다."""
import os
import sys
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'broom_witch'))
from key_user import key, keep_big  # noqa: E402

im = key('concept.png')
p = im.load()
for y in range(600, 700):          # Gemini 워터마크(오른쪽 아래 반짝이)
    for x in range(1200, 1310):
        p[x, y] = (0, 0, 0, 0)
print(keep_big(im, int(sys.argv[1]) if len(sys.argv) > 1 else 40))
im = im.crop(im.getbbox())
print(im.size)
im.save('concept_keyed.png')

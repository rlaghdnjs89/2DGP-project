"""PixelLab 애니메이션 결과를 <이름>/0.png..N.png로 받고, 4배 아닌 2배 확대 미리보기 시트(<이름>_sheet.png)를 만든다.
사용: python fetch.py <이름> <job_id> [프레임수=9]"""
import os
import sys
import urllib.request
from PIL import Image, ImageDraw

name, job = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 9
os.makedirs(name, exist_ok=True)
frames = []
for i in range(n):
    path = os.path.join(name, f'{i}.png')
    if not os.path.exists(path):
        url = f'https://api.pixellab.ai/mcp/images/{job}/download?index={i}'
        urllib.request.urlretrieve(url, path)
    frames.append(Image.open(path).convert('RGBA'))
S = 2
cols = min(n, 5)
rows = (n + cols - 1) // cols
w, h = frames[0].size
sheet = Image.new('RGBA', (cols * w * S, rows * h * S), (92, 96, 104, 255))
d = ImageDraw.Draw(sheet)
for i, f in enumerate(frames):
    x, y = (i % cols) * w * S, (i // cols) * h * S
    sheet.alpha_composite(f.resize((w * S, h * S), Image.NEAREST), (x, y))
    d.text((x + 6, y + 4), str(i), fill=(255, 255, 0, 255))
sheet.save(f'{name}_sheet.png')
print(name, [f.size for f in frames[:1]], [f.getbbox() for f in frames])

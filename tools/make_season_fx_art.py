"""스테이지 2 보스의 계절별 포털, 균열, 차원 절단 전환 시트를 assets/fx에 만든다.

실행: python tools/make_season_fx_art.py  (Pillow와 Node.js, 프로젝트 옆 C:/BladeShift/pixelfx 저장소가 필요하다. 게임 실행에는 필요 없다)

tools/render_season_fx.mjs가 여백을 두고 렌더링한 시트를 받아, 여백 끝에서 잘리는 희미한 빛 번짐을 가장자리로 갈수록 흐리게 하고
모든 프레임에 공통인 빈 여백을 잘라 다시 늘어놓는다.
"""
import json
import os
import subprocess
import tempfile

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
FX = os.path.join(TOOLS, '..', 'assets', 'fx')
SHEET_W = 2048
# 여백 끝에서 빛 번짐이 끊기지 않게 이 폭(px)에 걸쳐 투명하게 만든다.
EDGE_FADE = 20
# 이보다 옅은 빛은 잘라 낼 여백으로 친다.
MIN_ALPHA = 6


def fade_edges(frame):
    w, h = frame.size
    alpha = frame.getchannel('A')
    px = alpha.load()
    for y in range(h):
        for x in range(w):
            d = min(x, y, w - 1 - x, h - 1 - y)
            if d < EDGE_FADE and px[x, y]:
                px[x, y] = px[x, y] * d // EDGE_FADE
    frame.putalpha(alpha)


def trim(src, name, fade):
    sheet = Image.open(os.path.join(src, name + '.png')).convert('RGBA')
    with open(os.path.join(src, name + '.json'), encoding='utf-8') as f:
        data = json.load(f)
    frames = [sheet.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h'])) for r in (f['frame'] for f in data['frames'])]
    if fade:
        for frame in frames:
            fade_edges(frame)
    boxes = [f.getchannel('A').point(lambda a: 255 if a >= MIN_ALPHA else 0).getbbox() for f in frames]
    boxes = [b for b in boxes if b]
    left, top = min(b[0] for b in boxes), min(b[1] for b in boxes)
    right, bottom = max(b[2] for b in boxes), max(b[3] for b in boxes)
    w, h = right - left, bottom - top
    columns = max(1, SHEET_W // w)
    out = Image.new('RGBA', (w * min(columns, len(frames)), h * -(-len(frames) // columns)))
    for i, frame in enumerate(frames):
        out.paste(frame.crop((left, top, right, bottom)), (i % columns * w, i // columns * h))
    for i, f in enumerate(data['frames']):
        f['frame'] = {'x': i % columns * w, 'y': i // columns * h, 'w': w, 'h': h}
    pivot = data['meta']['pixelfx']['pivot']
    data['meta']['pixelfx']['pivot'] = [pivot[0] - left, pivot[1] - top]
    data['meta']['pixelfx']['frameSize'] = [w, h]
    data['meta']['size'] = {'w': out.width, 'h': out.height}
    data['meta']['image'] = name + '.png'
    out.save(os.path.join(FX, name + '.png'))
    with open(os.path.join(FX, name + '.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1)


def main():
    with tempfile.TemporaryDirectory() as out:
        subprocess.run(['node', os.path.join(TOOLS, 'render_season_fx.mjs'), out], check=True)
        for file in sorted(os.listdir(out)):
            if file.endswith('.json'):
                name = file[:-5]
                # 화면 전체를 덮는 칼날 전환은 화면 크기 그대로 둔다.
                if name.startswith('dimension-tear-'):
                    for ext in ('.png', '.json'):
                        with open(os.path.join(out, name + ext), 'rb') as f:
                            data = f.read()
                        with open(os.path.join(FX, name + ext), 'wb') as f:
                            f.write(data)
                else:
                    trim(out, name, fade=not name.startswith('rift-portal-burst-'))


if __name__ == '__main__':
    main()

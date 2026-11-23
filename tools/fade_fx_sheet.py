"""반복하는 pixelfx 시트를 한 번만 쓰도록 앞부분만 잘라, 서서히 나타났다가 사라지게 만든다.

실행: python tools/fade_fx_sheet.py <원본 시트.json> <저장 이름> <길이(초)> <나타나는 시간(초)> <사라지는 시간(초)>  (Pillow 필요)
assets/fx/<저장 이름>.png 와 .json 을 만든다.

- sunburst: pixelfx holy/sunburst를 렌더링한 시트에서 2.4초, 0.3초, 0.8초 (스테이지 1 보스 시체에서 터지는 빛)
"""
import json
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    src, name = sys.argv[1], sys.argv[2]
    length, fade_in, fade_out = (float(v) for v in sys.argv[3:6])
    with open(src, encoding='utf-8') as f:
        data = json.load(f)
    sheet = Image.open(os.path.join(os.path.dirname(src), data['meta']['image'])).convert('RGBA')
    w, h = data['meta']['pixelfx']['frameSize']
    frames, t = [], 0
    for frame in data['frames']:
        if t >= length:
            break
        r = frame['frame']
        cell = sheet.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h']))
        alpha = min(1, t / fade_in, (length - t) / fade_out)
        cell.putalpha(cell.getchannel('A').point(lambda a: int(a * alpha)))
        frames.append((cell, frame))
        t += frame['duration'] / 1000
    columns = data['meta']['pixelfx']['columns']
    rows = (len(frames) + columns - 1) // columns
    out = Image.new('RGBA', (columns * w, rows * h))
    for i, (cell, frame) in enumerate(frames):
        x, y = (i % columns) * w, (i // columns) * h
        out.paste(cell, (x, y))
        frame['frame'] = {'x': x, 'y': y, 'w': w, 'h': h}
    data['frames'] = [frame for _, frame in frames]
    meta = data['meta']
    meta['image'] = f'{name}.png'
    meta['size'] = {'w': out.width, 'h': out.height}
    meta['frameTags'] = [{'name': name, 'from': 0, 'to': len(frames) - 1, 'direction': 'forward'}]
    meta['pixelfx']['loop'] = False
    meta['pixelfx']['frames'] = len(frames)
    out.save(os.path.join(ROOT, 'assets', 'fx', f'{name}.png'))
    with open(os.path.join(ROOT, 'assets', 'fx', f'{name}.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f)
    print(f'{name}: {len(frames)} frames')


if __name__ == '__main__':
    main()

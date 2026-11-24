"""스테이지 1 보스 앞 구간(성문, 복도, 보스방) 그림을 게임용으로 만든다.

실행: python tools/make_castle_route_art.py  (Pillow와 Node.js, 프로젝트 옆 C:/BladeShift/pixelfx 저장소가 필요하다. 게임 실행에는 필요 없다)

tools/map_src/stage1/route/ 의 원본은 PixelLab 결과 그대로다.
- gate, corridor, hall: create_image_pro 640x360 장면. 아래 60줄은 지면 띠라 게임의 Ground가 그리므로 잘라 낸다.
- door_0~8: 닫힌 문(inpaint_image_pro_flash)에서 열린 문(gate의 문 부분)까지 animate_image_pixminimax로 이은 192x136 프레임.
- hall_left_empty, hall_right_empty: hall의 양쪽 화로 자리를 inpaint_image_pro_flash로 빈 바닥과 벽으로 채운 192x124 조각.
  게임이 그 자리에 pixelfx 화로(config.CASTLE_HALL_BRAZIERS)를 놓는다.
- hall_back: hall을 스타일과 참조로 넣은 create_image_pro 640x360 장면. 보스방 오른쪽에 이어지는 뒤편이다.
  보스방 오른쪽 끝 기둥과 나란히 서지 않게 왼쪽 끝 기둥(BACK_PILLAR_W)을 잘라 낸다.
성문은 하늘과 왼쪽 풍경을 지워 성벽과 문루만 남긴다. 달리기 배경 위로 밀려 들어오기 때문이다.
그림에 그려진 빗줄기는 게임의 비와 겹치므로 지운다.
"""
import json
import os
import subprocess
import tempfile
from collections import deque

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TOOLS, 'map_src', 'stage1', 'route')
ASSETS = os.path.join(TOOLS, '..', 'assets')
PIXELFX = 'C:/BladeShift/pixelfx'
FLOOR = 300
# 성문 그림에서 문 프레임이 놓이는 왼쪽 위 (원본 픽셀)
DOOR_AT = (340, 170)
# 복도에서 이음매 없이 반복되는 기둥 두 칸
CORRIDOR_TILE = (230, 569)
# 보스방의 화로를 지운 조각을 붙일 왼쪽 위 (원본 픽셀)
HALL_EMPTY_AT = {'hall_left_empty': (32, 176), 'hall_right_empty': (416, 176)}
# 반복 칸 안에서 기둥에 걸린 등롱 자리 (왼쪽, 위, 오른쪽, 아래). 게임이 그 자리에 횃불(config.CASTLE_CORRIDOR_TORCHES)을 걸므로
# 바로 아래 기둥을 위로 옮겨 덮어 지운다.
CORRIDOR_LANTERNS = ((11, 140, 28, 180), (183, 140, 201, 180))
# 플레이어 칼끝과 같은 스테이지 1 강조색으로 만든 8단계 크림슨
CRIMSON = ['#12040a', '#2e0a14', '#5a0f1e', '#7a1028', '#b81c30', '#e8263d', '#ff8a8a', '#ffffff']
# 포털이 버티는 동안(10~45%)과 터진 뒤 가라앉는 동안(115~100%) 쓰는 크기. 100%는 폭 28, 높이 44다.
PORTAL_SIZES = (10, 15, 20, 25, 30, 35, 40, 45, 100, 105, 110, 115)
# pixelfx PAL.shadow. 보스방 화로를 보랏빛 그림자 불로 바꾼다.
SHADOW = ['#050308', '#0f0a18', '#1c1230', '#2c1a4a', '#432468', '#5e3290', '#8048b8', '#a970e0']
SHEET_W = 2048
BACK_PILLAR_W = 52
# 보스방 뒤편 돌문 안을 채우는 포털(100%)의 가로, 세로 반지름. 성문 포털처럼 PORTAL_SIZES 크기마다 만든다. 팔레트는 pixelfx 기본 보라다.
BACK_PORTAL_SIZE = (30, 44)


def load(name):
    return Image.open(os.path.join(SRC, name + '.png')).convert('RGBA')


def lum(c):
    return c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11


def derain(im):
    """빗줄기는 좌우 2px 이웃보다 확 밝고 푸른 기가 도는 가는 선이다. 더 어두운 이웃 색으로 덮는다."""
    im = im.copy()
    px = im.load()
    for _ in range(2):
        src = im.copy().load()
        for y in range(im.height):
            for x in range(2, im.width - 2):
                c, left, right = src[x, y], src[x - 2, y], src[x + 2, y]
                if 0 in (c[3], left[3], right[3]):
                    continue
                if lum(c) > max(lum(left), lum(right)) + 22 and c[2] >= c[0]:
                    px[x, y] = left if lum(left) < lum(right) else right
    return im


def cut_gate(im):
    """위와 왼쪽 가장자리에서 안개 낀 하늘을 따라 칠해 지우고, 문루가 붙은 가장 큰 덩어리만 남긴다."""
    px = im.load()
    w, h = im.size

    def fog(c):
        return sum(c[:3]) > 120 and c[2] - c[0] >= 4

    def near(a, b):
        return sum(abs(a[i] - b[i]) for i in range(3)) < 45

    sky = set()
    queue = deque(p for p in [(x, 0) for x in range(w)] + [(0, y) for y in range(h)] if fog(px[p]))
    sky.update(queue)
    while queue:
        x, y = queue.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= n[0] < w and 0 <= n[1] < h and n not in sky and fog(px[n]) and near(px[n], px[x, y]):
                sky.add(n)
                queue.append(n)
    # 문루 지붕 한가운데에서 하늘이 아닌 곳을 따라 칠한다.
    keep = {(450, 50)}
    queue = deque(keep)
    while queue:
        x, y = queue.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= n[0] < w and 0 <= n[1] < h and n not in sky and n not in keep:
                keep.add(n)
                queue.append(n)
    out = Image.new('RGBA', im.size)
    out_px = out.load()
    for p in keep:
        out_px[p] = px[p]
    return out


def gate_art():
    gate = load('gate').crop((0, 0, 640, FLOOR))
    derain(cut_gate(gate)).save(os.path.join(ASSETS, 'map', 'castle_gate.png'))
    frames = [derain(load(f'door_{i}')) for i in range(9)]
    w, h = frames[0].size
    strip = Image.new('RGBA', (w * len(frames), h))
    for i, frame in enumerate(frames):
        strip.paste(frame, (i * w, 0))
    strip.save(os.path.join(ASSETS, 'map', 'castle_gate_door.png'))


def room_art():
    tile = load('corridor').crop((CORRIDOR_TILE[0], 0, CORRIDOR_TILE[1], FLOOR))
    for left, top, right, bottom in CORRIDOR_LANTERNS:
        tile.paste(tile.crop((left, bottom, right, 2 * bottom - top)), (left, top))
    tile.save(os.path.join(ASSETS, 'bg', 'castle_corridor.png'))
    hall = load('hall')
    for name, at in HALL_EMPTY_AT.items():
        hall.paste(load(name), at)
    hall.crop((0, 0, 640, FLOOR)).save(os.path.join(ASSETS, 'bg', 'castle_hall.png'))


def back_art():
    load('hall_back').crop((BACK_PILLAR_W, 0, 640, FLOOR)).save(os.path.join(ASSETS, 'bg', 'castle_hall_back.png'))
    with tempfile.TemporaryDirectory() as out:
        save_fx(*render('water/fountain', out), 'fountain')
        save_fx(*render('arcane/mana-burst', out), 'back-portal-burst')
        width, height = BACK_PORTAL_SIZE
        for size in PORTAL_SIZES:
            opts = {'width': round(width * size / 100), 'height': round(height * size / 100)}
            save_fx(*render('arcane/portal', os.path.join(out, str(size)), opts, fps=15), f'back-portal-{size}')


def render(effect, out, opts=None, fps=None):
    args = ['node', 'tools/render.mjs', effect, '--sheet', '--no-actor', '--bg', 'none', '--out', out]
    if opts:
        args += ['--opts', json.dumps(opts)]
    if fps:
        args += ['--fps', str(fps)]
    subprocess.run(args, cwd=PIXELFX, check=True, stdout=subprocess.DEVNULL)
    name = effect.split('/')[1]
    folder = os.path.join(out, effect)
    with open(os.path.join(folder, name + '.json'), encoding='utf-8') as f:
        data = json.load(f)
    return Image.open(os.path.join(folder, name + '.png')).convert('RGBA'), data


def save_fx(sheet, data, name):
    """빈 여백을 모든 프레임에 공통으로 잘라 다시 늘어놓는다. 작은 포털은 캔버스 대부분이 비어 있다.
    텍스처 한 장이 너무 넓으면 그래픽 카드가 못 올릴 수 있어 SHEET_W 폭으로 줄을 바꾼다."""
    frames = [sheet.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h'])) for r in (f['frame'] for f in data['frames'])]
    boxes = [f.getbbox() for f in frames if f.getbbox()]
    left, top = min(b[0] for b in boxes), min(b[1] for b in boxes)
    right, bottom = max(b[2] for b in boxes), max(b[3] for b in boxes)
    w, h = right - left, bottom - top
    columns = SHEET_W // w
    out = Image.new('RGBA', (w * min(columns, len(frames)), h * -(-len(frames) // columns)))
    for i, frame in enumerate(frames):
        out.paste(frame.crop((left, top, right, bottom)), (i % columns * w, i // columns * h))
    for i, f in enumerate(data['frames']):
        f['frame'] = {'x': i % columns * w, 'y': i // columns * h, 'w': w, 'h': h}
    pivot = data['meta']['pixelfx']['pivot']
    data['meta']['pixelfx']['pivot'] = [pivot[0] - left, pivot[1] - top]
    data['meta']['size'] = {'w': out.width, 'h': out.height}
    data['meta']['image'] = name + '.png'
    out.save(os.path.join(ASSETS, 'fx', name + '.png'))
    with open(os.path.join(ASSETS, 'fx', name + '.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1)


def fx_art():
    with tempfile.TemporaryDirectory() as out:
        save_fx(*render('fire/torch', out), 'torch')
        save_fx(*render('arcane/mana-burst', out, {'palette': CRIMSON}), 'portal-burst')
        save_fx(*render('fire/brazier', out, {'palette': SHADOW}, fps=15), 'brazier-shadow')
        for size in PORTAL_SIZES:
            opts = {'palette': CRIMSON, 'width': round(28 * size / 100), 'height': round(44 * size / 100)}
            save_fx(*render('arcane/portal', os.path.join(out, str(size)), opts, fps=15), f'castle-portal-{size}')


if __name__ == '__main__':
    gate_art()
    room_art()
    back_art()
    fx_art()

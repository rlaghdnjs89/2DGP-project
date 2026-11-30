"""PixelLab으로 만든 초록 배경 플레이어 시트를 게임용 스트립으로 바꾼다.

실행: python tools/make_player_art.py 1  (Pillow 필요, 게임 실행에는 필요 없다)

tools/player_src/stage<N>/<애니메이션>.png 를 읽어 assets/player/stage<N>/ 에 같은 이름의 스트립과 meta.json을 쓴다.
시트의 프레임은 칼이 옆 프레임에 겹치기도 해서 열 간격으로 자를 수 없다.
그래서 몸통(가는 칼과 끈을 깎아 낸 덩어리)을 프레임마다 하나씩 찾고, 각 픽셀을 이어진 길로 가장 가까운 몸통에 붙인다.
"""
import json
import os
import sys
from collections import deque

from PIL import Image, ImageChops, ImageFilter

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(TOOLS, '..')

# 화면에서 idle 캐릭터(머리 끝부터 발끝까지)의 높이. 보이는 몸이 충돌 판정과 어긋나지 않게 히트박스 PLAYER_H(100)에 맞춘다.
# 한 스테이지의 시트는 모두 같은 크기로 그렸으므로 idle에서 구한 배율을 모든 시트에 쓴다.
IDLE_HEIGHT = 100
# 발 아래로 남기는 여백. 발이 히트박스 바닥에 닿도록 게임에서 이만큼 내려 그린다.
FOOT_PAD = 2
# 스테이지에 없는 애니메이션은 게임에서 스테이지 1 그림을 쓴다.
# hold: 끝까지 재생한 뒤 마지막 프레임에 머문다.
# frames: 시트에서 찾을 프레임 수. keep: 찾은 프레임 중 쓸 것. fps: 게임의 기본 재생 속도 대신 쓸 값.
# own_cell: 칼을 길게 뻗어 넓은 동작이라 칸 너비를 따로 잡는다. 다른 동작의 칸(과 그 칸에 맞춰 만든 빛, 기운 그림)은 그대로다.
SHEETS = {
    # 어둠에 잠식된 삿갓 검객
    'stage1': {
        'idle': {'frames': 5},
        # 스테이지 1 시작 시 바닥에 누워 있다가 일어나는 동작. 마지막 일어선 자세에 머문다.
        'wakeup': {'frames': 5, 'hold': True, 'fps': 5},
        'run': {'frames': 8},
        # 뛰어오르며 무릎을 당기는 동작과 다리를 펴며 내려오는 동작이라 반복하지 않고 마지막 프레임에 머문다.
        'rise': {'frames': 3, 'hold': True},
        'fall': {'frames': 3, 'hold': True},
        # 달리다 점점 낮아지는 동작이라 반복하지 않고 마지막 프레임에 머문다.
        # 히트박스는 처음부터 낮으므로 낮은 자세에 빨리 닿게 빠르게 재생한다.
        'slide': {'frames': 3, 'hold': True, 'fps': 16},
        'slash': {'frames': 4},
        'dash': {'frames': 3},
        'hit': {'frames': 3},
        # 힘을 모으는 1.6초(charge-up 이펙트의 터지는 시점) 동안 칼을 한 번만 끝까지 들어 올리고 그 자세로 머문다.
        'charge': {'frames': 5, 'hold': True, 'fps': 3},
        # 터진 뒤 느린 시간 동안 처음의 치켜든 자세로 돌아가지 않게 내리벤 자세에 머문다.
        'cut': {'frames': 6, 'hold': True},
        # 막는 시간이 짧아 칼을 빠르게 들어 올리고 막는 자세에 머문다.
        'guard_high': {'frames': 3, 'hold': True, 'fps': 20},
        'guard_mid': {'frames': 3, 'hold': True, 'fps': 20},
        # 검사를 처치한 마무리 베기. 목을 치는 가로 베기와 낮게 웅크려 허리를 베는 가로 베기이고, 베어 낸 자세에 머문다.
        # 처치한 칼이 곧 마무리 베기이므로 치켜드는 예비 동작은 빼고 베는 순간부터 쓴다. 검사의 죽음 그림과 같은 순간에 시작한다.
        'finish_neck': {'frames': 8, 'keep': (3, 4, 5, 6, 7), 'hold': True, 'fps': 14},
        'finish_torso': {'frames': 6, 'keep': (1, 2, 3, 4, 5), 'hold': True, 'fps': 12},
        # 초속발도로 적 뒤에 선 뒤 칼의 피를 털고 내리는 동작. 칼집이 없어 넣지 않고 내린 자세에 머문다.
        'sheathe': {'frames': 6, 'hold': True, 'fps': 12},
        # 참격(stage1_player_pose.png): 칼자루를 쥔 손을 앞으로 내밀고 검은 칼날을 허리 뒤로 늘어뜨린 낮은 자세로 기를 모으고,
        # 머리 위로 치켜들었다가 땅을 훑듯 낮게 베어 낸 자세에 머문다.
        'wave_charge': {'frames': 4, 'hold': True, 'fps': 16, 'own_cell': True},
        'wave_hold': {'frames': 4, 'fps': 8, 'own_cell': True},
        'wave_release': {'frames': 4, 'hold': True, 'own_cell': True},
    },
    # 어둠에서 조금 풀려난 붉은 머리 검객. 왼팔에 아직 어둠이 남아 있다.
    'stage2': {
        'idle': {'frames': 4},
        # 스테이지 2 결계 미궁의 회랑에서 깨어나는 동작. 선 자세에서 엎드려 쓰러지는 PixelLab 동작(wakeup_src)을 거꾸로 골라 붙였다.
        'wakeup': {'frames': 6, 'hold': True, 'fps': 6},
        'run': {'frames': 6},
        'rise': {'frames': 4, 'hold': True},
        'fall': {'frames': 3, 'hold': True},
        'slide': {'frames': 3, 'hold': True, 'fps': 16},
        # 칼집에서 뽑으며 베는 발도술
        'slash': {'frames': 4},
        'dash': {'frames': 3},
        'hit': {'frames': 4},
        # 칼자루를 쥐고 낮게 웅크려 발도를 준비하는 자세에 머문다.
        'charge': {'frames': 5, 'hold': True, 'fps': 3},
        # 웅크린 자세에서 칼을 뽑아 비스듬히 올려 벤 자세에 머문다.
        'cut': {'frames': 6, 'hold': True},
        'guard_high': {'frames': 3, 'hold': True, 'fps': 20},
        'guard_mid': {'frames': 3, 'hold': True, 'fps': 20},
        # 시트는 베는 순간부터 그렸다.
        'finish_neck': {'frames': 5, 'hold': True, 'fps': 14},
        'finish_torso': {'frames': 5, 'hold': True, 'fps': 12},
        # 초속발도로 적 뒤에 선 뒤 칼을 허리의 칼집에 밀어 넣는 동작. 칼집에 넣은 자세에 머문다.
        'sheathe': {'frames': 8, 'hold': True, 'fps': 14},
        # 참격(stage2_player_pose.png): 앞 무릎에 손을 얹고 깊이 웅크려 칼을 머리 뒤로 높이 치켜든 자세로 기를 모으고, 땅까지 내리벤다.
        'wave_charge': {'frames': 4, 'hold': True, 'fps': 16, 'own_cell': True},
        'wave_hold': {'frames': 4, 'fps': 8, 'own_cell': True},
        'wave_release': {'frames': 4, 'hold': True, 'own_cell': True},
    },
    # 어둠에서 완전히 풀려난 검객. 겉옷 없이 와인색 기모노와 회색 하카마, 눈가에 사선 흉터가 있다.
    'stage3': {
        'idle': {'frames': 4},
        # 바로 발도할 수 있게 오른손은 배 앞으로 나온 칼자루를, 왼손은 허리의 칼집을 쥔 채 달린다. 칼집 끝은 등 뒤를 향한다.
        # 5프레임이라 기본 16fps면 다리가 빨라 보여서, 한 걸음이 스테이지 2(6프레임 16fps)와 비슷한 길이가 되게 늦춘다.
        'run': {'frames': 5, 'fps': 13},
        'rise': {'frames': 4, 'hold': True},
        'fall': {'frames': 3, 'hold': True},
        # 앉지 않고 상체를 앞으로 깊이 숙인 채 발로 미끄러진다.
        'slide': {'frames': 3, 'hold': True, 'fps': 16},
        'slash': {'frames': 4},
        'dash': {'frames': 3},
        'hit': {'frames': 4},
        'charge': {'frames': 5, 'hold': True, 'fps': 3},
        'cut': {'frames': 6, 'hold': True},
        'guard_high': {'frames': 3, 'hold': True, 'fps': 20},
        'guard_mid': {'frames': 3, 'hold': True, 'fps': 20},
        'finish_neck': {'frames': 5, 'hold': True, 'fps': 14},
        'finish_torso': {'frames': 5, 'hold': True, 'fps': 12},
        'sheathe': {'frames': 7, 'hold': True, 'fps': 12},
        # 참격(stage3_player_pose.png): 다리를 넓게 벌리고 두 손으로 쥔 칼을 얼굴 옆에 들어 칼끝을 앞 아래로 겨눈 자세로 기를 모으고,
        # 앞으로 깊이 내디디며 칼끝이 땅에 닿을 듯 내리벤다.
        'wave_charge': {'frames': 5, 'hold': True, 'fps': 16, 'own_cell': True},
        'wave_hold': {'frames': 4, 'fps': 8, 'own_cell': True},
        'wave_release': {'frames': 4, 'hold': True, 'own_cell': True},
    },
}


def key_green(img):
    """초록 배경을 투명하게 하고 가장자리에 번진 초록을 뺀다. 연기처럼 초록과 섞인 픽셀은 반투명이 된다."""
    img = img.convert('RGB')
    r, g, b = img.split()
    green = ImageChops.darker(ImageChops.subtract(g, r), ImageChops.subtract(g, b))
    alpha = green.point(lambda v: 255 if v < 25 else 0 if v > 110 else int(255 * (110 - v) / 85))
    g = ImageChops.darker(g, ImageChops.lighter(r, b))
    return Image.merge('RGBA', (r, g, b, alpha))


def components(mask):
    """mask(0/255 L 이미지)의 연결 요소를 (넓이, 픽셀 목록)으로 돌려준다."""
    w, h = mask.size
    px = mask.load()
    seen = [[False] * w for _ in range(h)]
    found = []
    for y in range(h):
        for x in range(w):
            if px[x, y] and not seen[y][x]:
                seen[y][x] = True
                queue, pixels = deque([(x, y)]), []
                while queue:
                    cx, cy = queue.popleft()
                    pixels.append((cx, cy))
                    for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if 0 <= nx < w and 0 <= ny < h and px[nx, ny] and not seen[ny][nx]:
                            seen[ny][nx] = True
                            queue.append((nx, ny))
                found.append(pixels)
    return found


def split_frames(img, count):
    """img를 프레임 count개로 나눠 (프레임 이미지, 몸통 중심 x, 발 y)를 왼쪽부터 돌려준다. 좌표는 img 기준이다."""
    w, h = img.size
    mask = img.getchannel('A').point(lambda v: 255 if v >= 128 else 0)
    core_mask = mask.filter(ImageFilter.MinFilter(7))
    cores = sorted(components(core_mask), key=len, reverse=True)[:count]
    cores.sort(key=lambda pixels: min(x for x, _ in pixels))
    owner = [[-1] * w for _ in range(h)]
    px = mask.load()
    queue = deque()
    for i, pixels in enumerate(cores):
        for x, y in pixels:
            owner[y][x] = i
            queue.append((x, y))
    # 모든 몸통에서 동시에 퍼져 나가 먼저 닿은 몸통이 그 픽셀을 갖는다.
    while queue:
        x, y = queue.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and px[nx, ny] and owner[ny][nx] < 0:
                owner[ny][nx] = owner[y][x]
                queue.append((nx, ny))
    # 반투명 가장자리와 연기는 가장 가까운 불투명 픽셀의 주인을 따른다.
    alpha = img.getchannel('A').load()
    queue = deque((x, y) for y in range(h) for x in range(w) if owner[y][x] >= 0)
    while queue:
        x, y = queue.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and alpha[nx, ny] and owner[ny][nx] < 0:
                owner[ny][nx] = owner[y][x]
                queue.append((nx, ny))

    src = img.load()
    frames = []
    for i, pixels in enumerate(cores):
        frame = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        dst = frame.load()
        for y in range(h):
            row = owner[y]
            for x in range(w):
                if row[x] == i:
                    dst[x, y] = src[x, y]
        center_x = (min(x for x, _ in pixels) + max(x for x, _ in pixels)) / 2
        solid = frame.getchannel('A').point(lambda v: 255 if v >= 128 else 0)
        frames.append((frame, center_x, solid.getbbox()[3]))
    return frames


def main(stage):
    name = f'stage{stage}'
    src_dir = os.path.join(TOOLS, 'player_src', name)
    out_dir = os.path.join(ROOT, 'assets', 'player', name)
    os.makedirs(out_dir, exist_ok=True)
    specs = SHEETS[name]
    sheets = {anim: key_green(Image.open(os.path.join(src_dir, anim + '.png'))) for anim in specs}
    idle_box = sheets['idle'].getchannel('A').point(lambda v: 255 if v >= 128 else 0).getbbox()
    scale = IDLE_HEIGHT / (idle_box[3] - idle_box[1])

    placed = {}
    for anim, spec in specs.items():
        sheet = sheets[anim]
        small = sheet.resize((round(sheet.width * scale), round(sheet.height * scale)), Image.LANCZOS)
        frames = split_frames(small, spec['frames'])
        placed[anim] = [frames[i] for i in spec.get('keep', range(len(frames)))]

    # 뒤집어 그려도 몸통이 같은 자리에 오도록 칸의 가운데를 몸통 중심에 맞춘다.
    def cell_width(frames):
        half_w = 0
        for frame, center_x, _ in frames:
            left, _, right, _ = frame.getbbox()
            half_w = max(half_w, center_x - left, right - center_x)
        return int(half_w * 2) + 2

    cell_w = cell_width([frame for anim, frames in placed.items() if not specs[anim].get('own_cell') for frame in frames])
    above = max(feet_y - frame.getbbox()[1] for frames in placed.values() for frame, _, feet_y in frames)
    cell_h = int(above) + FOOT_PAD + 1
    own_w = {}
    for anim, frames in placed.items():
        w = cell_w
        if specs[anim].get('own_cell'):
            w = own_w[anim] = cell_width(frames)
        strip = Image.new('RGBA', (w * len(frames), cell_h), (0, 0, 0, 0))
        for i, (frame, center_x, feet_y) in enumerate(frames):
            dx = round(i * w + w / 2 - center_x)
            dy = round(cell_h - FOOT_PAD - feet_y)
            box = frame.getbbox()
            strip.alpha_composite(frame.crop(box), (box[0] + dx, box[1] + dy))
        strip.save(os.path.join(out_dir, anim + '.png'))
        print(anim, len(frames), 'frames')
    with open(os.path.join(out_dir, 'meta.json'), 'w', encoding='utf-8') as f:
        fps = {anim: spec['fps'] for anim, spec in specs.items() if 'fps' in spec}
        hold = [anim for anim, spec in specs.items() if spec.get('hold')]
        json.dump({'frame_w': cell_w, 'frame_ws': own_w, 'center_y': cell_h / 2 - FOOT_PAD, 'fps': fps, 'hold': hold}, f)
    print('cell', cell_w, cell_h)


if __name__ == '__main__':
    main(int(sys.argv[1]))

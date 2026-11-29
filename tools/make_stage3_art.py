"""스테이지 3 보스 루트 맵 3종(성채 입구, 심연의 회랑, 심연의 옥좌)과
스테이지 3 보스(심연의 집행자) 폭주 주먹 격투 스프라이트를 게임용 PNG로 만든다.

실행: python tools/make_stage3_art.py
"""
import math
import os
import sys
from collections import deque

from PIL import Image, ImageChops, ImageEnhance, ImageOps

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from make_art import dissolve, save, strip, tint_all  # noqa: E402

MAP_SRC = os.path.join(TOOLS, 'map_src', 'stage3', 'route')
BOSS_SRC = os.path.join(TOOLS, 'monster_src', 'boss3')
ASSETS = os.path.join(TOOLS, '..', 'assets')

# boss.py의 Executor 상수와 정확히 맞춘다.
EXEC_FRAME_W = 298
EXEC_FRAME_H = 208
EXEC_BODY_X = 149
EXEC_FEET_Y = 204
# exec_idle.png 기준 발끝에서 뿔 끝까지의 높이(px)
EXEC_TARGET_H = 146

DEATH_TINTS = (
    (0.15, (235, 110, 100)),
    (0.32, (205, 55, 62)),
    (0.52, (150, 26, 40)),
    (0.72, (98, 18, 28)),
    (0.90, (58, 10, 18)),
)


def make_route_maps():
    """640x360 해상도(게임에서 SPRITE_SCALE=2 -> 1280x720)로 3개 보스 루트 맵을 저장한다.
    지면 경계(GROUND_TOP=120 -> 원본 위에서 300px)가 석재 바닥 윗면과 맞도록 정렬한다."""
    specs = (
        ('abyss_gate_raw.png', 'bg/abyss_gate.png', -6),
        ('abyss_corridor_raw.png', 'bg/abyss_corridor.png', -6),
        ('abyss_boss_raw.png', 'bg/abyss_boss.png', -4),
    )
    for src_name, dst_rel, shift_y in specs:
        im = Image.open(os.path.join(MAP_SRC, src_name)).convert('RGBA')
        im = im.resize((640, 360), Image.Resampling.LANCZOS)
        if shift_y != 0:
            shifted = Image.new('RGBA', (640, 360))
            shifted.paste(im, (0, shift_y))
            if shift_y < 0:
                # 아래쪽 빈 줄을 바닥 가장자리 색으로 채운다.
                strip_row = im.crop((0, 359, 640, 360))
                for y in range(360 + shift_y, 360):
                    shifted.paste(strip_row, (0, y))
            else:
                strip_row = im.crop((0, 0, 640, 1))
                for y in range(0, shift_y):
                    shifted.paste(strip_row, (0, y))
            im = shifted
        dst = os.path.join(ASSETS, dst_rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        im.save(dst)
        print('saved', dst_rel, im.size)


def remove_white_bg(im):
    """가장자리에서 BFS로 흰 배경을 투명하게 지우고, 외곽의 연한 회색 JPEG 번짐도 부드럽게 정리한다."""
    im = im.convert('RGBA')
    w, h = im.size
    px = im.load()

    def is_bg(r, g, b):
        return r > 228 and g > 228 and b > 228 and max(r, g, b) - min(r, g, b) < 24

    visited = [[False] * w for _ in range(h)]
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_bg(*px[x, y][:3]) and not visited[y][x]:
                visited[y][x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg(*px[x, y][:3]) and not visited[y][x]:
                visited[y][x] = True
                q.append((x, y))

    while q:
        x, y = q.popleft()
        px[x, y] = (0, 0, 0, 0)
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx] and is_bg(*px[nx, ny][:3]):
                visited[ny][nx] = True
                q.append((nx, ny))

    # 닫힌 흰 구멍(다리 사이, 팔 사이 등)도 순백이면 투명 처리
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a and r > 240 and g > 240 and b > 240 and max(r, g, b) - min(r, g, b) < 16:
                px[x, y] = (0, 0, 0, 0)

    # 외곽 1px 흰/밝은 회색 헤일로 제거
    to_clear = []
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            r, g, b, a = px[x, y]
            if not a:
                continue
            near_trans = any(px[nx, ny][3] == 0 for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
            if near_trans and min(r, g, b) > 175 and max(r, g, b) - min(r, g, b) < 35:
                to_clear.append((x, y))
    for x, y in to_clear:
        px[x, y] = (0, 0, 0, 0)

    # 작은 고립 점(4px 이하 잡음) 정리
    return im


def slice_fist_poses():
    """exec_fist_poses_raw.png에서 연결 성분으로 4개 포즈(가드, 차지, 펀치, 내려찍기)를 겹침 없이 분리해 왼쪽을 보도록 뒤집는다."""
    raw = remove_white_bg(Image.open(os.path.join(BOSS_SRC, 'exec_fist_poses_raw.png')))
    w, h = raw.size
    px = raw.load()
    visited = [[False] * w for _ in range(h)]
    comps = []
    for y in range(h):
        for x in range(w):
            if px[x, y][3] > 0 and not visited[y][x]:
                pts = []
                q = deque([(x, y)])
                visited[y][x] = True
                while q:
                    cx, cy = q.popleft()
                    pts.append((cx, cy))
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            nx, ny = cx + dx, cy + dy
                            if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx] and px[nx, ny][3] > 0:
                                visited[ny][nx] = True
                                q.append((nx, ny))
                comps.append(pts)

    # 가장 큰 4개 덩어리가 4개의 캐릭터 본체다.
    comps.sort(key=len, reverse=True)
    mains = comps[:4]
    extras = comps[4:]
    # 왼쪽부터 오른쪽 순서로 정렬(가드, 차지, 펀치, 내려찍기)
    mains.sort(key=lambda pts: sum(x for x, _ in pts) / len(pts))
    centers = [(sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)) for pts in mains]
    buckets = [list(pts) for pts in mains]
    # 흩어진 작은 불티/잔해 조각(10px 이상)은 가장 가까운 본체에 합친다.
    for pts in extras:
        if len(pts) < 4:
            continue
        mx = sum(x for x, _ in pts) / len(pts)
        my = sum(y for _, y in pts) / len(pts)
        best = min(range(4), key=lambda i: math.hypot(mx - centers[i][0], my - centers[i][1]))
        if math.hypot(mx - centers[best][0], my - centers[best][1]) < 260:
            buckets[best].extend(pts)

    poses = []
    for i, pts in enumerate(buckets):
        xs = [x for x, _ in pts]
        ys = [y for _, y in pts]
        x0, x1, y0, y1 = min(xs), max(xs) + 1, min(ys), max(ys) + 1
        im = Image.new('RGBA', (x1 - x0, y1 - y0))
        ipx = im.load()
        for x, y in pts:
            ipx[x - x0, y - y0] = px[x, y]
        print(f'pose {i}: pixels={len(pts)} size={im.size} x=[{x0},{x1}] y=[{y0},{y1}]')
        # 원본은 오른쪽을 보므로 좌우 반전해 왼쪽(기본 보스 방향)을 보게 한다.
        poses.append(ImageOps.mirror(im))
    return poses


def fit_to_exec_frame(img, scale_mul=1.0, dx=0, dy=0, body_bias=0.5):
    """EXEC_FRAME_W x EXEC_FRAME_H 프레임에 발바닥(EXEC_FEET_Y)과 몸통 중심(EXEC_BODY_X)을 맞춰 배치한다."""
    # 포즈 4(내려찍기)처럼 숙인 자세는 원래 키가 더 낮으므로 통일된 기준 배율로 축소한다.
    target_h = int(round(img.height * scale_mul))
    target_w = int(round(img.width * scale_mul))
    resized = img.resize((target_w, target_h), Image.Resampling.NEAREST)
    canvas = Image.new('RGBA', (EXEC_FRAME_W, EXEC_FRAME_H))
    # 몸통이 중앙(EXEC_BODY_X)에 오도록 배치
    px = int(round(EXEC_BODY_X - target_w * body_bias + dx))
    py = int(round(EXEC_FEET_Y - target_h + dy))
    canvas.alpha_composite(resized, (max(0, px), max(0, py)),
                           (max(0, -px), max(0, -py), target_w, target_h))
    return canvas


def add_crimson_aura(frame, phase, intensity=1.0):
    """폭주 상태의 주먹과 갑옷 가장자리에 일렁이는 붉은 기운을 미세하게 입힌다."""
    out = frame.copy()
    w, h = out.size
    px = out.load()
    glow = Image.new('RGBA', (w, h))
    gpx = glow.load()
    # 이미 주황/붉은 불꽃이 있는 픽셀을 찾아 위쪽으로 흔들리는 불티를 얹는다.
    for y in range(2, h - 2):
        for x in range(2, w - 2):
            r, g, b, a = px[x, y]
            if a > 120 and r > 155 and r - b > 80:
                shimmer = 0.5 + 0.5 * math.sin(phase * 2 * math.pi + x * 0.17 + y * 0.13)
                if shimmer > 0.45:
                    oy = -1 if shimmer < 0.75 else -2
                    ox = 1 if math.sin(phase * 2 * math.pi + y * 0.25) > 0 else -1
                    nx, ny = max(0, min(w - 1, x + ox)), max(0, min(h - 1, y + oy))
                    alpha = int(min(220, (110 + 95 * shimmer) * intensity))
                    col = (255, int(90 + 90 * shimmer), int(45 + 35 * shimmer), alpha)
                    if px[nx, ny][3] < 80:
                        gpx[nx, ny] = col
    out.alpha_composite(glow)
    return out


def make_variant(base_frame, dx=0, dy=0, tilt=0.0, bright=1.0, aura_phase=0.0, aura_power=1.0):
    f = base_frame
    if tilt != 0.0:
        f = f.rotate(tilt, resample=Image.Resampling.NEAREST, center=(EXEC_BODY_X, EXEC_FEET_Y))
    if dx != 0 or dy != 0:
        shifted = Image.new('RGBA', f.size)
        shifted.alpha_composite(f, (max(0, dx), max(0, dy)),
                                (max(0, -dx), max(0, -dy), f.width, f.height))
        f = shifted
    if bright != 1.0:
        rgb = ImageEnhance.Brightness(f.convert('RGB')).enhance(bright)
        r, g, b = rgb.split()
        f = Image.merge('RGBA', (r, g, b, f.split()[3]))
    return add_crimson_aura(f, aura_phase, aura_power)


def save_strip_pair(name, frames):
    save(strip(frames), f'monster/{name}.png')
    save(strip([tint_all(f, (255, 255, 255)) for f in frames]), f'monster/{name}_flash.png')


def make_fist_sprites():
    guard_raw, windup_raw, punch_raw, slam_raw = slice_fist_poses()
    # Pose 1(가드) 높이를 EXEC_TARGET_H(146px)에 맞추는 공통 축소 배율을 계산한다.
    base_scale = EXEC_TARGET_H / guard_raw.height
    print('base_scale:', base_scale, 'heights:', [int(p.height * base_scale) for p in (guard_raw, windup_raw, punch_raw, slam_raw)])

    # 각 포즈의 몸통 위치가 EXEC_BODY_X에 오도록 body_bias 조정 (왼쪽을 보므로 망토가 오른쪽에 있음 -> body_bias ~0.38..0.46)
    guard = fit_to_exec_frame(guard_raw, base_scale, dx=0, dy=0, body_bias=0.40)
    windup = fit_to_exec_frame(windup_raw, base_scale, dx=4, dy=0, body_bias=0.44)
    punch = fit_to_exec_frame(punch_raw, base_scale, dx=-14, dy=0, body_bias=0.46)
    slam = fit_to_exec_frame(slam_raw, base_scale, dx=-10, dy=2, body_bias=0.42)

    # 1. Idle (호흡 + 불꽃 일렁임 4프레임)
    idle_frames = [
        make_variant(guard, dy=0, aura_phase=0.0),
        make_variant(guard, dy=-2, bright=1.06, aura_phase=0.25),
        make_variant(guard, dy=-1, bright=1.10, aura_phase=0.5),
        make_variant(guard, dy=1, aura_phase=0.75),
    ]
    # 2. Walk (공격적인 전진 스텝 4프레임)
    walk_frames = [
        make_variant(guard, dx=-3, dy=0, tilt=3.0, aura_phase=0.0),
        make_variant(guard, dx=-5, dy=-4, tilt=5.0, bright=1.08, aura_phase=0.25),
        make_variant(guard, dx=-2, dy=0, tilt=2.0, aura_phase=0.5),
        make_variant(guard, dx=-6, dy=-3, tilt=4.5, bright=1.08, aura_phase=0.75),
    ]
    # 3. Windup (주먹을 뒤로 당기며 에너지 응집 4프레임)
    windup_frames = [
        make_variant(windup, dx=2, dy=0, bright=1.05, aura_phase=0.0, aura_power=1.2),
        make_variant(windup, dx=5, dy=1, tilt=-2.0, bright=1.14, aura_phase=0.33, aura_power=1.5),
        make_variant(windup, dx=6, dy=2, tilt=-3.0, bright=1.22, aura_phase=0.66, aura_power=1.8),
        make_variant(windup, dx=5, dy=1, tilt=-2.5, bright=1.28, aura_phase=0.9, aura_power=2.0),
    ]
    # 4. Punch (폭발적 정권 돌진 3프레임)
    punch_frames = [
        make_variant(punch, dx=-8, dy=-2, tilt=2.0, bright=1.25, aura_phase=0.1, aura_power=1.8),
        make_variant(punch, dx=-14, dy=0, tilt=1.0, bright=1.18, aura_phase=0.45, aura_power=1.6),
        make_variant(punch, dx=-10, dy=0, tilt=0.0, bright=1.08, aura_phase=0.8, aura_power=1.2),
    ]
    # 5. Uppercut (아래에서 치솟는 어퍼컷 3프레임)
    uppercut_frames = [
        make_variant(slam, dx=-4, dy=2, tilt=4.0, bright=1.12, aura_phase=0.0, aura_power=1.4),
        make_variant(punch, dx=-10, dy=-12, tilt=-16.0, bright=1.30, aura_phase=0.35, aura_power=2.0),
        make_variant(windup, dx=-6, dy=-16, tilt=-12.0, bright=1.18, aura_phase=0.75, aura_power=1.6),
    ]
    # 6. Slam (지면 분쇄 주먹 내려찍기 3프레임)
    slam_frames = [
        make_variant(slam, dx=-6, dy=-6, tilt=5.0, bright=1.25, aura_phase=0.1, aura_power=1.9),
        make_variant(slam, dx=-10, dy=3, tilt=2.0, bright=1.20, aura_phase=0.45, aura_power=1.8),
        make_variant(slam, dx=-8, dy=2, tilt=0.0, bright=1.08, aura_phase=0.8, aura_power=1.3),
    ]
    # 7. Recover (숨 고르기 3프레임)
    recover_frames = [
        make_variant(slam, dx=0, dy=2, bright=0.92, aura_phase=0.0, aura_power=0.7),
        make_variant(guard, dx=2, dy=4, tilt=4.0, bright=0.94, aura_phase=0.4, aura_power=0.6),
        make_variant(guard, dx=1, dy=2, tilt=2.0, bright=0.96, aura_phase=0.8, aura_power=0.6),
    ]
    # 8. Groggy (무릎 꿇고 휘청 3프레임)
    groggy_frames = [
        make_variant(slam, dx=4, dy=12, tilt=8.0, bright=0.82, aura_phase=0.0, aura_power=0.3),
        make_variant(slam, dx=6, dy=14, tilt=10.0, bright=0.78, aura_phase=0.5, aura_power=0.2),
        make_variant(slam, dx=5, dy=13, tilt=9.0, bright=0.80, aura_phase=0.8, aura_power=0.2),
    ]

    for name, frames in (
        ('exec_fist_idle', idle_frames),
        ('exec_fist_walk', walk_frames),
        ('exec_fist_windup', windup_frames),
        ('exec_fist_punch', punch_frames),
        ('exec_fist_uppercut', uppercut_frames),
        ('exec_fist_slam', slam_frames),
        ('exec_fist_recover', recover_frames),
        ('exec_fist_groggy', groggy_frames),
    ):
        save_strip_pair(name, frames)

    # 폭주(맨주먹) 상태 전용 사망 스프라이트
    death = [tint_all(guard, (255, 230, 225))]
    for i, (amount, tint) in enumerate(DEATH_TINTS):
        death.append(dissolve(guard, amount, 131 + i, tint, 6 + i * 8))
    save(strip(death), 'monster/exec_fist_death.png')
    print('saved all exec_fist_* strips!')


if __name__ == '__main__':
    make_route_maps()
    make_fist_sprites()

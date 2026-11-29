"""스테이지 2 보스 진입 연출용 빗자루 마녀 울며 애원하는 스프라이트 시트를 만든다.

생성 파일:
- assets/monster/broom_plead.png        (128x112 x 4프레임, 두 손을 모으고 울며 애원)
- assets/monster/broom_cry_point.png    (128x112 x 4프레임, 울면서 플레이어를 손가락질)
- assets/monster/broom_cry_face.png     (96x96 x 4프레임, FaceCloseup용 우는 얼굴)
- assets/monster/broom_cry_face_flash.png
"""
from collections import deque
import os
import sys

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from make_art import save, strip, tint_all  # noqa: E402

FRAME_W, FRAME_H = 128, 112
FACE_SIZE = 96

PLEAD_SRC = r'C:\Users\ST-USER\.gemini\antigravity\brain\ebe582da-a864-44e0-85ec-8b77497918a2\broom_witch_begging_sprite_1795853666279.jpg'
FACE_SRC = r'C:\Users\ST-USER\.gemini\antigravity\brain\ebe582da-a864-44e0-85ec-8b77497918a2\witch_bawling_pleading_portrait_v2_1795853694317.jpg'
PANIC_PATH = os.path.join(TOOLS, '..', 'assets', 'monster', 'broom_panic.png')
PANIC_CAST_PATH = os.path.join(TOOLS, '..', 'assets', 'monster', 'broom_panic_cast.png')
FACE_REF_PATH = os.path.join(TOOLS, '..', 'assets', 'monster', 'broom_face.png')


def is_chroma_green(r, g, b):
    return g > 110 and g > r + 40 and g > b + 40


def chroma_key(path):
    """초록 배경(#00FF00)을 바깥쪽부터 제거하고, 남은 테두리의 초록 번짐만 정리한다. 시안색 눈물(b가 높음)은 보존한다."""
    im = Image.open(path).convert('RGBA')
    w, h = im.size
    px = im.load()

    # 바깥 경계에서 연결된 초록 배경을 먼저 투명 처리한다.
    bg = [[False] * w for _ in range(h)]
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_chroma_green(*px[x, y][:3]):
                bg[y][x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if not bg[y][x] and is_chroma_green(*px[x, y][:3]):
                bg[y][x] = True
                q.append((x, y))
    while q:
        cx, cy = q.popleft()
        px[cx, cy] = (0, 0, 0, 0)
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if 0 <= nx < w and 0 <= ny < h and not bg[ny][nx] and is_chroma_green(*px[nx, ny][:3]):
                bg[ny][nx] = True
                q.append((nx, ny))

    # 닫힌 틈(팔과 소매 사이 등)에 남은 순수 초록 배경도 함께 지운다.
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a and g > 140 and g > r + 60 and g > b + 60:
                px[x, y] = (0, 0, 0, 0)

    # 투명에 맞닿은 가장자리의 초록 번짐(JPEG 경계)을 제거한다.
    for _ in range(2):
        to_clear = []
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if not a:
                    continue
                near_empty = any(
                    0 <= nx < w and 0 <= ny < h and px[nx, ny][3] == 0
                    for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
                )
                if near_empty and g > max(r, b) + 22:
                    to_clear.append((x, y))
        for xy in to_clear:
            px[xy] = (0, 0, 0, 0)

    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a and g > max(r, b) + 12 and b < 150:
                px[x, y] = (r, max(r, b), b, a)
    return im


def remove_small_specks(im, min_size=12):
    w, h = im.size
    px = im.load()
    seen = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if px[x, y][3] and not seen[y][x]:
                q, pts = deque([(x, y)]), []
                seen[y][x] = True
                while q:
                    cx, cy = q.popleft()
                    pts.append((cx, cy))
                    for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx] and px[nx, ny][3]:
                            seen[ny][nx] = True
                            q.append((nx, ny))
                if len(pts) < min_size:
                    for xy in pts:
                        px[xy] = (0, 0, 0, 0)


def crisp_resize(im, target_w, target_h):
    """알파는 반투명 없이 0/255로, 색상은 선명하게 축소한다."""
    resized = im.resize((target_w, target_h), Image.Resampling.NEAREST)
    px = resized.load()
    for y in range(target_h):
        for x in range(target_w):
            r, g, b, a = px[x, y]
            if a < 128:
                px[x, y] = (0, 0, 0, 0)
            else:
                if g > max(r, b) + 16 and b < 150:
                    g = max(r, b)
                px[x, y] = (r, g, b, 255)
    return resized


def draw_tear_drops(im, drops):
    """(x, y, color) 목록을 1~2px 눈물방울로 찍는다."""
    px = im.load()
    w, h = im.size
    for x, y, color in drops:
        if 0 <= x < w and 0 <= y < h:
            px[x, y] = color


def make_plead_strip():
    ref = Image.open(PANIC_PATH).convert('RGBA').crop((0, 0, FRAME_W, FRAME_H))
    ref_box = ref.getbbox()
    ref_w, ref_h = ref_box[2] - ref_box[0], ref_box[3] - ref_box[1]
    ref_cx = (ref_box[0] + ref_box[2]) // 2
    ref_cy = (ref_box[1] + ref_box[3]) // 2

    keyed = chroma_key(PLEAD_SRC)
    remove_small_specks(keyed, 40)
    cropped = keyed.crop(keyed.getbbox())

    # broom_panic 첫 프레임과 같은 폭·높이 비율로 맞춘다.
    scale = min(ref_w / cropped.width, ref_h / cropped.height)
    tw, th = max(1, round(cropped.width * scale)), max(1, round(cropped.height * scale))
    body = crisp_resize(cropped, tw, th)
    remove_small_specks(body, 4)

    ox = ref_cx - tw // 2
    oy = ref_cy - th // 2

    # 4프레임: 흐느끼며 1px씩 들썩이고 시안색 눈물방울이 흩날린다.
    cyan = (115, 225, 255, 255)
    white = (225, 250, 255, 255)
    dark = (40, 130, 200, 255)
    offsets = ((0, 0), (0, 1), (-1, 1), (0, 0))
    # 얼굴(안경 양옆) 기준 흩날리는 눈물방울 좌표
    eye_lx, eye_ly = ox + round(tw * 0.24), oy + round(th * 0.25)
    eye_rx, eye_ry = ox + round(tw * 0.42), oy + round(th * 0.26)
    drop_patterns = (
        [(eye_lx - 4, eye_ly + 6, cyan), (eye_lx - 5, eye_ly + 7, white), (eye_rx + 5, eye_ry + 8, cyan)],
        [(eye_lx - 6, eye_ly + 10, cyan), (eye_lx - 6, eye_ly + 11, dark), (eye_rx + 7, eye_ry + 12, white), (eye_lx - 2, eye_ly + 3, white)],
        [(eye_lx - 8, eye_ly + 14, dark), (eye_lx - 3, eye_ly + 5, cyan), (eye_rx + 8, eye_ry + 16, cyan), (eye_rx + 4, eye_ry + 5, white)],
        [(eye_lx - 5, eye_ly + 8, white), (eye_lx - 7, eye_ly + 12, cyan), (eye_rx + 6, eye_ry + 10, cyan), (eye_rx + 9, eye_ry + 18, dark)],
    )
    frames = []
    for (dx, dy), drops in zip(offsets, drop_patterns):
        canvas = Image.new('RGBA', (FRAME_W, FRAME_H), (0, 0, 0, 0))
        canvas.paste(body, (ox + dx, oy + dy), body)
        draw_tear_drops(canvas, drops)
        frames.append(canvas)
    save(strip(frames), 'monster/broom_plead.png')
    print('broom_plead.png', len(frames), 'body', (tw, th), 'at', (ox, oy))


def make_cry_point_strip():
    """기존 broom_panic_cast의 손가락질 프레임(3~6)에 시안색 눈물 줄기와 튀는 방울을 얹는다."""
    sheet = Image.open(PANIC_CAST_PATH).convert('RGBA')
    cyan = (115, 225, 255, 255)
    white = (225, 250, 255, 255)
    deep = (55, 165, 230, 255)
    frames = []
    # 프레임 3, 4, 5, 6은 앞으로 손가락을 찌르며 비명을 지르는 자세다.
    for idx, src_i in enumerate((3, 4, 5, 6)):
        frame = sheet.crop((src_i * FRAME_W, 0, (src_i + 1) * FRAME_W, FRAME_H)).copy()
        # broom_panic_cast에서 얼굴 안경 위치(약 x=40~53, y=35~42)
        phase = idx % 2
        tears = [
            # 왼쪽 눈에서 아래로 흐르는 눈물 줄기
            (41, 39, white if phase == 0 else cyan),
            (40, 40, cyan), (41, 40, cyan),
            (39, 41, cyan), (40, 41, white if phase else cyan),
            (38, 42, deep), (39, 42, cyan),
            # 오른쪽 눈에서 아래로 흐르는 눈물 줄기
            (48, 39, white if phase else cyan),
            (48, 40, cyan), (49, 40, cyan),
            (49, 41, white if phase == 0 else cyan), (50, 41, cyan),
            (50, 42, cyan), (51, 42, deep),
            # 흩날리는 눈물방울
            (36 - idx, 43 + idx, cyan),
            (35 - idx, 44 + idx, white),
            (52 + idx, 43 + idx, cyan),
            (53 + idx, 44 + idx, deep),
        ]
        draw_tear_drops(frame, tears)
        frames.append(frame)
    save(strip(frames), 'monster/broom_cry_point.png')
    print('broom_cry_point.png', len(frames))


def make_cry_face_strip():
    ref = Image.open(FACE_REF_PATH).convert('RGBA').crop((0, 0, FACE_SIZE, FACE_SIZE))
    ref_box = ref.getbbox()
    ref_w, ref_h = ref_box[2] - ref_box[0], ref_box[3] - ref_box[1]

    keyed = chroma_key(FACE_SRC)
    remove_small_specks(keyed, 40)
    cropped = keyed.crop(keyed.getbbox())

    # broom_face(96x96)와 같이 아래 가장자리에 맞춘다.
    scale = min((FACE_SIZE - 4) / cropped.width, (FACE_SIZE - 4) / cropped.height)
    tw, th = max(1, round(cropped.width * scale)), max(1, round(cropped.height * scale))
    face = crisp_resize(cropped, tw, th)
    remove_small_specks(face, 4)

    ox = (FACE_SIZE - tw) // 2
    oy = FACE_SIZE - th

    # 4프레임: 흐느끼며 1px 위아래 흔들림 + 눈물 반짝임
    white = (230, 252, 255, 255)
    cyan = (115, 225, 255, 255)
    offsets = ((0, 0), (0, 1), (0, 0), (1, 1))
    shimmers = (
        [(ox + round(tw * 0.31), oy + round(th * 0.56), white), (ox + round(tw * 0.53), oy + round(th * 0.54), white)],
        [(ox + round(tw * 0.30), oy + round(th * 0.60), white), (ox + round(tw * 0.54), oy + round(th * 0.59), white), (ox + round(tw * 0.27), oy + round(th * 0.62), cyan)],
        [(ox + round(tw * 0.32), oy + round(th * 0.54), white), (ox + round(tw * 0.55), oy + round(th * 0.62), white)],
        [(ox + round(tw * 0.29), oy + round(th * 0.58), white), (ox + round(tw * 0.52), oy + round(th * 0.56), white), (ox + round(tw * 0.56), oy + round(th * 0.64), cyan)],
    )
    frames = []
    for (dx, dy), dots in zip(offsets, shimmers):
        canvas = Image.new('RGBA', (FACE_SIZE, FACE_SIZE), (0, 0, 0, 0))
        canvas.paste(face, (ox + dx, oy + dy), face)
        draw_tear_drops(canvas, dots)
        frames.append(canvas)
    save(strip(frames), 'monster/broom_cry_face.png')
    save(strip([tint_all(f, (255, 255, 255)) for f in frames]), 'monster/broom_cry_face_flash.png')
    print('broom_cry_face.png', len(frames), 'face', (tw, th), 'ref_box', (ref_w, ref_h))


if __name__ == '__main__':
    make_plead_strip()
    make_cry_point_strip()
    make_cry_face_strip()

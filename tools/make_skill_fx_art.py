"""스킬트리 스킬과 심연 폭주의 이펙트 시트를 assets/fx와 assets/player/stage3에 만든다.

실행: python tools/make_skill_fx_art.py  (Pillow와 Node.js, 프로젝트 옆 C:/BladeShift/pixelfx 저장소가 필요하다. 게임 실행에는 필요 없다)

- skill-wave: 참격의 검기. PixelLab VFX Creator의 wave_slash(tools/fx_src/skills/wave.*)에서 초승달이 다 자란 프레임만 골라
  초승달 앞 끝을 한자리에 맞춘 반복 시트다. 날아가는 움직임은 게임이 준다.
- skill-iai-cut: 초속발도의 베기선. PixelLab dash_slash(tools/fx_src/skills/iai.*). 기준점은 베기선 가운데다.
- rampage-flames: 심연 폭주 중 등 뒤에서 솟는 불길. PixelLab aura_flames를 스테이지 3 달리기 그림에 맞춰 만든 것(tools/fx_src/skills/rampage_flames.*).
  기준점은 발이다.
- skill-wave-charge: 참격의 기를 모으는 동안 몸 둘레를 도는 빛 알갱이. PixelLab orbit_motes(tools/fx_src/skills/wave_charge.*). 기준점은 발이다.
- divine-shield, resurrection: 방어막과 부활. pixelfx holy/divine-shield, holy/resurrection.
- assets/player/stage3/<동작>_aura.png, <동작>_eyes.png: 심연 폭주 중 몸을 감싸는 진홍 테두리와 눈에서 뒤로 흐르는 빛.
  눈은 프레임마다 머리 쪽의 푸르스름한 흰자 픽셀을 찾아 그 자리에 둔다.
"""
import json
import os
import shutil
import subprocess
import tempfile
from collections import deque

from PIL import Image, ImageChops, ImageFilter

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(TOOLS, '..')
SRC = os.path.join(TOOLS, 'fx_src', 'skills')
FX = os.path.join(ROOT, 'assets', 'fx')
STAGE3 = os.path.join(ROOT, 'assets', 'player', 'stage3')
PIXELFX = 'C:/BladeShift/pixelfx'

# wave_slash에서 초승달이 다 자라 날아가는 프레임(0부터)
WAVE_FRAMES = range(4, 11)
# 초승달 앞 끝을 맞출 x와 반복 시트의 폭. 초승달 뒤로 흩어지는 불티가 들어가게 넓다.
WAVE_FRONT = 76
WAVE_W = 82
WAVE_MS = 60
# 몸 둘레 테두리: 몸에 붙은 1px과 그 바깥 1px의 색
AURA_INNER = (255, 86, 58, 215)
AURA_OUTER = (176, 18, 40, 130)
# 눈빛: 눈 한가운데, 둘레, 그 바깥의 옅은 빛무리, 뒤로 흐르는 빛의 색과 길이(px). 빛줄기는 눈 가까이에서 두 줄로 굵다.
EYE_CORE = (255, 246, 214, 255)
EYE_GLOW = (255, 132, 70, 230)
EYE_HALO = (255, 96, 56, 110)
EYE_TRAIL = (255, 80, 48)
EYE_TRAIL_LEN = 14
EYE_TRAIL_THICK = 6
# 얼굴을 찾는 머리 높이(몸 위쪽에서 이만큼의 비율), 얼굴로 볼 살빛 덩어리의 최소 픽셀 수, 흰자를 찾는 얼굴 윗부분의 비율
HEAD_RATIO = 0.3
FACE_MIN = 12
EYE_FACE_RATIO = 0.6


def write_sheet(name, frames, durations, pivot, loop):
    """같은 크기의 프레임을 가로로 늘어놓고 pixelfx 시트와 같은 JSON을 쓴다."""
    w, h = frames[0].size
    sheet = Image.new('RGBA', (w * len(frames), h), (0, 0, 0, 0))
    for i, frame in enumerate(frames):
        sheet.paste(frame, (i * w, 0))
    sheet.save(os.path.join(FX, f'{name}.png'))
    data = {
        'frames': [{'filename': f'{name} {i}', 'frame': {'x': i * w, 'y': 0, 'w': w, 'h': h}, 'duration': ms}
                   for i, ms in enumerate(durations)],
        'meta': {'image': f'{name}.png', 'size': {'w': sheet.width, 'h': h},
                 'pixelfx': {'name': name, 'loop': loop, 'frames': len(frames), 'frameSize': [w, h], 'pivot': list(pivot)}},
    }
    with open(os.path.join(FX, f'{name}.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f)
    print(name, len(frames), 'frames', w, h, 'pivot', pivot)


def exported_frames(png, data):
    sheet = Image.open(os.path.join(SRC, png)).convert('RGBA')
    return [sheet.crop((f['frame']['x'], f['frame']['y'], f['frame']['x'] + f['frame']['w'], f['frame']['y'] + f['frame']['h']))
            for f in data['frames']]


def largest_component(img):
    """img에서 가장 큰 불투명 덩어리의 경계 상자."""
    w, h = img.size
    alpha = img.getchannel('A').load()
    seen = set()
    best = []
    for y in range(h):
        for x in range(w):
            if alpha[x, y] < 128 or (x, y) in seen:
                continue
            seen.add((x, y))
            queue, pixels = deque([(x, y)]), []
            while queue:
                cx, cy = queue.popleft()
                pixels.append((cx, cy))
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < w and 0 <= ny < h and alpha[nx, ny] >= 128 and (nx, ny) not in seen:
                        seen.add((nx, ny))
                        queue.append((nx, ny))
            if len(pixels) > len(best):
                best = pixels
    xs, ys = [p[0] for p in best], [p[1] for p in best]
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1


def make_wave():
    with open(os.path.join(SRC, 'wave.json'), encoding='utf-8') as f:
        data = json.load(f)
    frames = exported_frames('wave.png', data)
    h = frames[0].height
    out, crescent_w = [], 0
    for i in WAVE_FRAMES:
        left, _, right, _ = largest_component(frames[i])
        crescent_w = max(crescent_w, right - left)
        frame = Image.new('RGBA', (WAVE_W, h), (0, 0, 0, 0))
        frame.paste(frames[i], (WAVE_FRONT - right, 0))
        out.append(frame)
    write_sheet('skill-wave', out, [WAVE_MS] * len(out), (WAVE_FRONT - crescent_w // 2, h // 2), True)


def make_iai():
    with open(os.path.join(SRC, 'iai.json'), encoding='utf-8') as f:
        data = json.load(f)
    frames = exported_frames('iai.png', data)
    union = frames[0].getbbox()
    for frame in frames[1:]:
        box = frame.getbbox()
        if box:
            union = (min(union[0], box[0]), min(union[1], box[1]), max(union[2], box[2]), max(union[3], box[3]))
    pivot = ((union[0] + union[2]) // 2, (union[1] + union[3]) // 2)
    write_sheet('skill-iai-cut', frames, [f['duration'] for f in data['frames']], pivot, False)


def make_part(source, name):
    """PixelLab VFX Creator가 부품 하나만 내보낸 격자 시트(source.png와 매니페스트 source.json)를 반복 시트로 옮긴다."""
    with open(os.path.join(SRC, f'{source}.json'), encoding='utf-8') as f:
        manifest = json.load(f)
    clip = manifest['clips'][0]
    w, h = clip['frame']['w'], clip['frame']['h']
    columns = clip['sheets'][0]['columns']
    sheet = Image.open(os.path.join(SRC, f'{source}.png')).convert('RGBA')
    frames = [sheet.crop(((i % columns) * w, (i // columns) * h, (i % columns + 1) * w, (i // columns + 1) * h)) for i in range(clip['frames'])]
    # 매니페스트의 offset은 발에서 프레임 왼쪽 위까지다.
    pivot = (-clip['offset']['x'], -clip['offset']['y'])
    write_sheet(name, frames, [manifest['frame_ms']] * len(frames), pivot, True)


def copy_pixelfx():
    with tempfile.TemporaryDirectory() as out:
        subprocess.run(['node', 'tools/render.mjs', 'holy/divine-shield', 'holy/resurrection', '--sheet', '--out', out], cwd=PIXELFX, check=True)
        for effect in ('holy/divine-shield', 'holy/resurrection'):
            name = effect.split('/')[1]
            for ext in ('png', 'json'):
                shutil.copy(os.path.join(out, effect, f'{name}.{ext}'), os.path.join(FX, f'{name}.{ext}'))


def is_skin(pixel):
    r, g, b, a = pixel
    return a == 255 and r > 150 and r > g > b and r - b > 40


def face_box(frame, top, head_bottom):
    """머리 높이에서 가장 위에 있는 살빛 덩어리(얼굴)의 경계 상자. 들어 올린 손보다 얼굴이 위에 있다."""
    w = frame.width
    px = frame.load()
    seen = set()
    best = None
    for y in range(top, head_bottom):
        for x in range(w):
            if (x, y) in seen or not is_skin(px[x, y]):
                continue
            seen.add((x, y))
            queue, pixels = deque([(x, y)]), []
            while queue:
                cx, cy = queue.popleft()
                pixels.append((cx, cy))
                for nx in range(cx - 1, cx + 2):
                    for ny in range(cy - 1, cy + 2):
                        if 0 <= nx < w and top <= ny < head_bottom and (nx, ny) not in seen and is_skin(px[nx, ny]):
                            seen.add((nx, ny))
                            queue.append((nx, ny))
            if len(pixels) >= FACE_MIN:
                xs, ys = [p[0] for p in pixels], [p[1] for p in pixels]
                box = (min(xs), min(ys), max(xs) + 1, max(ys) + 1)
                if best is None or box[1] < best[1]:
                    best = box
    return best


def find_eye(frame):
    """(얼굴 경계 상자, 눈)을 돌려준다. 눈은 얼굴 윗부분에서 찾은 푸르스름한 흰자 픽셀 중 가장 앞쪽(오른쪽)이다.
    얼굴이 머리카락에 가리면 둘 다 None이고, 흰자 빛깔이 뭉개진 얼굴이면 눈만 None이다."""
    box = frame.getbbox()
    if not box:
        return None, None
    left, top, right, bottom = box
    face = face_box(frame, top, top + int((bottom - top) * HEAD_RATIO))
    if face is None:
        return None, None
    f_left, f_top, f_right, f_bottom = face
    px = frame.load()
    found = []
    for y in range(f_top, f_top + max(2, int((f_bottom - f_top) * EYE_FACE_RATIO))):
        for x in range(f_left - 1, f_right + 1):
            r, g, b, a = px[x, y]
            if a == 255 and b > r + 4 and g > r and r + g + b > 200:
                found.append((x, y))
    return face, (max(found) if found else None)


def eye_offsets(found):
    """흰자를 찾은 프레임들에서 얼굴 오른쪽 위 모서리부터 눈까지의 평균 거리."""
    pairs = [(eye[0] - face[2], eye[1] - face[1]) for face, eye in found if eye]
    if not pairs:
        return None
    return round(sum(dx for dx, _ in pairs) / len(pairs)), round(sum(dy for _, dy in pairs) / len(pairs))


def make_rage(name, frame_w, fallback):
    """fallback은 이 동작에서 흰자를 하나도 못 찾았을 때 쓰는 얼굴에서 눈까지의 거리다."""
    strip = Image.open(os.path.join(STAGE3, f'{name}.png')).convert('RGBA')
    count = strip.width // frame_w
    aura = Image.new('RGBA', strip.size, (0, 0, 0, 0))
    eyes = Image.new('RGBA', strip.size, (0, 0, 0, 0))
    frames = [strip.crop((i * frame_w, 0, (i + 1) * frame_w, strip.height)) for i in range(count)]
    found = [find_eye(frame) for frame in frames]
    # 흰자가 뭉개진 프레임은 같은 동작의 다른 프레임에서 얼굴과 눈 사이 거리를 빌려 온다.
    offset = eye_offsets(found) or fallback
    placed = 0
    for i, frame in enumerate(frames):
        body = frame.getchannel('A').point(lambda v: 255 if v >= 128 else 0)
        near = body.filter(ImageFilter.MaxFilter(3))
        far = near.filter(ImageFilter.MaxFilter(3))
        inner = ImageChops.subtract(near, body)
        outer = ImageChops.subtract(far, near)
        layer = Image.new('RGBA', frame.size, (0, 0, 0, 0))
        layer.paste(Image.new('RGBA', frame.size, AURA_OUTER), mask=outer)
        layer.paste(Image.new('RGBA', frame.size, AURA_INNER), mask=inner)
        aura.paste(layer, (i * frame_w, 0))
        face, eye = found[i]
        if face is None:
            continue
        if eye is None:
            eye = (face[2] + offset[0], face[1] + offset[1])
        placed += 1
        ex, ey = eye[0] + i * frame_w, eye[1]
        for dx in range(-2, 4):
            for dy in range(-2, 3):
                eyes.putpixel((ex + dx, ey + dy), EYE_HALO)
        for k in range(1, EYE_TRAIL_LEN + 1):
            alpha = int(230 * (1 - k / (EYE_TRAIL_LEN + 1)))
            eyes.putpixel((ex - 1 - k, ey + k // 6), EYE_TRAIL + (alpha,))
            if k <= EYE_TRAIL_THICK:
                eyes.putpixel((ex - 1 - k, ey + k // 6 - 1), EYE_TRAIL + (alpha // 2,))
        for dx, dy in ((-1, 0), (2, 0), (0, -1), (1, -1), (0, 1), (1, 1)):
            eyes.putpixel((ex + dx, ey + dy), EYE_GLOW)
        eyes.putpixel((ex, ey), EYE_CORE)
        eyes.putpixel((ex + 1, ey), EYE_CORE)
    aura.save(os.path.join(STAGE3, f'{name}_aura.png'))
    eyes.save(os.path.join(STAGE3, f'{name}_eyes.png'))
    print(name, f'eyes {placed}/{count}')


def main():
    make_wave()
    make_iai()
    make_part('rampage_flames', 'rampage-flames')
    make_part('wave_charge', 'skill-wave-charge')
    copy_pixelfx()
    with open(os.path.join(STAGE3, 'meta.json'), encoding='utf-8') as f:
        frame_w = json.load(f)['frame_w']
    names = [file[:-4] for file in sorted(os.listdir(STAGE3)) if file.endswith('.png') and not file[:-4].endswith(('_glow', '_aura', '_eyes'))]
    # 어느 동작에서도 흰자를 못 찾으면 달리기에서 잰 거리를 쓴다.
    run = Image.open(os.path.join(STAGE3, 'run.png')).convert('RGBA')
    fallback = eye_offsets([find_eye(run.crop((i * frame_w, 0, (i + 1) * frame_w, run.height))) for i in range(run.width // frame_w)])
    for name in names:
        make_rage(name, frame_w, fallback)


if __name__ == '__main__':
    main()

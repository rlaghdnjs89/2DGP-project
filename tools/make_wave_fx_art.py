"""참격의 이펙트 시트를 assets/fx에 만든다.

실행: python tools/make_wave_fx_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

원본은 PixelLab VFX Creator로 만들어 tools/fx_src/wave에 둔 것이다.
- fire_l<단>.png/json: 바닥을 기어가는 불길. 앞쪽 불꽃이 가장 높고 뒤로 갈수록 낮다. 단이 오를수록 불꽃 수와 높이, 불티가 늘어난다.
  fire 램프로 그렸으므로 스테이지마다 색을 바꿔 wave-fire-s<스테이지>-l<단>을 만든다. 기준점은 맨 앞 불꽃의 뿌리다.
- aura_s<스테이지>/: 기를 모으는 동안 등 뒤에서 솟는 기운(aura_flames). 스테이지 1은 검게, 2는 검붉게, 3은 붉게 그렸다.
  스테이지 3은 몸에서 튀는 노란 불똥(part-sparks)이 따로 있다. 기준점은 발이다.
- levelup_s<스테이지>.png/json: 단이 오를 때 몸에서 퍼지는 고리와 빛살. 기준점은 가운데다.
"""
import json
import os

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TOOLS, 'fx_src', 'wave')
FX = os.path.join(TOOLS, '..', 'assets', 'fx')

# 불길의 맨 앞 불꽃 뿌리(원본 176x84 캔버스 좌표)
FIRE_PIVOT = (152, 76)
# fire 램프의 색을 밝기 순서대로 바꿀 스테이지별 색(어두운 색부터). 스테이지 1은 붉은 심지의 검은 불길,
# 스테이지 2는 검붉은 불길, 스테이지 3은 노란 심지의 붉은 불길이다.
STAGE_RAMPS = {
    1: ('#000000', '#07040a', '#120a16', '#1e1022', '#2e1430', '#4a1630', '#7a1a32', '#b0243a', '#e04a52'),
    2: ('#0c0103', '#1e0207', '#36050d', '#540915', '#740e1e', '#961628', '#b82232', '#d23a40', '#e8645a'),
    3: ('#2a0304', '#560808', '#860e0e', '#b61614', '#dc2418', '#f24a20', '#ff7a2c', '#ffc04a', '#fff0b0'),
}


def hex_rgb(code):
    return tuple(int(code[i:i + 2], 16) for i in (1, 3, 5))


def luminance(rgb):
    r, g, b = rgb[:3]
    return 0.299 * r + 0.587 * g + 0.114 * b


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


def texture_packer_frames(stem):
    """VFX Creator가 내보낸 시트와 JSON(TexturePacker 꼴)에서 프레임과 길이(ms)를 읽는다."""
    sheet = Image.open(os.path.join(SRC, f'{stem}.png')).convert('RGBA')
    with open(os.path.join(SRC, f'{stem}.json'), encoding='utf-8') as f:
        data = json.load(f)
    frames = [sheet.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h'])) for r in (f['frame'] for f in data['frames'])]
    return frames, [f['duration'] for f in data['frames']]


def manifest_clip(folder, clip):
    """게임 팩(manifest.json)의 clip 하나를 프레임 목록과 발 기준점으로 읽는다."""
    with open(os.path.join(SRC, folder, 'manifest.json'), encoding='utf-8') as f:
        manifest = json.load(f)
    info = next(c for c in manifest['clips'] if c['name'] == clip)
    w, h = info['frame']['w'], info['frame']['h']
    frames = []
    for sheet_info in info['sheets']:
        sheet = Image.open(os.path.join(SRC, folder, sheet_info['file'])).convert('RGBA')
        for i in range(sheet_info['frames']):
            col, row = i % sheet_info['columns'], i // sheet_info['columns']
            frames.append(sheet.crop((col * w, row * h, (col + 1) * w, (row + 1) * h)))
    pivot = (-info['offset']['x'], -info['offset']['y'])
    return frames, [manifest['frame_ms']] * len(frames), pivot


def recolor(frames, ramp):
    """불길의 색을 밝기 순서대로 ramp의 색으로 바꾼다. 원본 색이 ramp보다 많으면 가까운 단계로 모은다."""
    colors = sorted({px[:3] for frame in frames for px in frame.get_flattened_data() if px[3]}, key=luminance)
    targets = [hex_rgb(code) for code in ramp]
    mapping = {color: targets[round(i * (len(targets) - 1) / max(1, len(colors) - 1))] for i, color in enumerate(colors)}
    out = []
    for frame in frames:
        frame = frame.copy()
        frame.putdata([mapping[px[:3]] + (px[3],) if px[3] else px for px in frame.get_flattened_data()])
        out.append(frame)
    return out


def main():
    for level in (1, 2, 3):
        frames, durations = texture_packer_frames(f'fire_l{level}')
        for stage, ramp in STAGE_RAMPS.items():
            write_sheet(f'wave-fire-s{stage}-l{level}', recolor(frames, ramp), durations, FIRE_PIVOT, True)
    for stage in (1, 2, 3):
        frames, durations, pivot = manifest_clip(f'aura_s{stage}', 'part-aura_flames')
        write_sheet(f'wave-aura-s{stage}', frames, durations, pivot, True)
        frames, durations = texture_packer_frames(f'levelup_s{stage}')
        w, h = frames[0].size
        write_sheet(f'wave-levelup-s{stage}', frames, durations, (w // 2, h // 2), False)
    frames, durations, pivot = manifest_clip('aura_s3', 'part-sparks')
    write_sheet('wave-sparks-s3', frames, durations, pivot, True)


if __name__ == '__main__':
    main()

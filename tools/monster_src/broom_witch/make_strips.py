"""PixMiniMax 결과(anim/)에서 비행·시전 프레임을 골라 게임용 스트립(128x112 프레임)과 미리보기 GIF를 만든다."""
from PIL import Image

FRAME_W, FRAME_H, TOP = 128, 112, 6  # 128x128 캔버스에서 위 6px부터 112px을 잘라 쓴다
# 원본 격자 샘플링 베이스(base128_v2)로 뽑은 v2. 1-7번은 paste_face.py로 얼굴을 베이스와 같게 되돌린 _face 파일을 쓴다.
PICK = {
    'fly': ('fly_v2', range(0, 8)),    # 0과 8이 같은 프레임이라 8은 뺀다
    'cast': ('cast_v2', range(1, 9)),  # 1: 손가락 들기, 2-4: 얼굴 옆으로 모으기, 5-7: 찌르기, 8: 복귀
}


def frame_path(run, i):
    return f'anim/{run}_{i}.png' if i in (0, 8) else f'anim/{run}_{i}_face.png'


def frames(name):
    run, idx = PICK[name]
    return [Image.open(frame_path(run, i)).convert('RGBA').crop((0, TOP, FRAME_W, TOP + FRAME_H)) for i in idx]


def strip(fs):
    out = Image.new('RGBA', (FRAME_W * len(fs), FRAME_H))
    for i, f in enumerate(fs):
        out.alpha_composite(f, (i * FRAME_W, 0))
    return out


def gif(fs, path, ms, scale=3):
    bg = []
    for f in fs:
        b = Image.new('RGBA', f.size, (58, 52, 72, 255))
        b.alpha_composite(f)
        bg.append(b.convert('RGB').resize((f.width * scale, f.height * scale), Image.NEAREST))
    bg[0].save(path, save_all=True, append_images=bg[1:], duration=ms, loop=0)


if __name__ == '__main__':
    for name, ms in (('fly', 125), ('cast', 90)):
        fs = frames(name)
        strip(fs).save(f'broom_{name}.png')
        gif(fs, f'preview_{name}.gif', ms)
        print(name, len(fs), [f.getbbox() for f in fs][:2])

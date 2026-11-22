"""PixelLab으로 만든 스테이지 1 장애물 그림을 게임 크기로 조립한다.

실행: python tools/make_castle_obstacle_art.py  (Pillow 필요, 게임 실행에는 필요 없다)

tools/map_src/stage1/<이름>.png 는 create_image_pro_flash 결과 그대로다. 그림에 맞춰 판정 크기(config.py)를 정했으므로
그림을 줄이거나 늘리지 않고 여백만 자르거나 채운다. 천장까지 닿는 장애물은 반복되는 구간을 위로 이어 붙여 늘린다.
"""
import os

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TOOLS, 'map_src', 'stage1')
OUT = os.path.join(TOOLS, '..', 'assets', 'map')
# 바닥 위 70에서 화면 꼭대기(720)까지를 원본 픽셀(게임의 절반)로 잰 높이
CEILING_H = 265
# 진자 도끼 그림의 가운데 줄이 축이다. 날 아래 끝은 축에서 295줄(게임에서 590) 아래다.
# config의 PENDULUM_PIVOT_Y(780)에서 바닥 위 70(190)까지의 거리이고, 축은 화면 위 바깥에 있다.
PENDULUM_PIVOT = 297
PENDULUM_DROP = 295


def load(name):
    im = Image.open(os.path.join(SRC, name + '.png')).convert('RGBA')
    return im.crop(im.getbbox())


def save(im, name):
    im.save(os.path.join(OUT, name + '.png'))


def pad(im, w, h):
    """가로는 가운데, 세로는 바닥에 맞춰 투명하게 채운다."""
    out = Image.new('RGBA', (w, h))
    out.paste(im, ((w - im.width) // 2, h - im.height))
    return out


def extend_up(im, band_top, band_bottom, height):
    """band_top~band_bottom 줄을 위로 반복해 붙여 height까지 늘린다. band_top 위는 버린다."""
    body = im.crop((0, band_top, im.width, im.height))
    band = im.crop((0, band_top, im.width, band_bottom))
    while body.height < height:
        grown = Image.new('RGBA', (im.width, body.height + band.height))
        grown.paste(band, (0, 0))
        grown.paste(body, (0, band.height))
        body = grown
    return body.crop((0, body.height - height, im.width, body.height))


def drop_columns(im, xs):
    out = Image.new('RGBA', (im.width - len(xs), im.height))
    for i, x in enumerate(x for x in range(im.width) if x not in xs):
        out.paste(im.crop((x, 0, x + 1, im.height)), (i, 0))
    return out


def chain_strip(height):
    chain = load('chain')
    # 고리 하나(11줄)를 반복한다.
    link = chain.crop((0, 12, chain.width, 23))
    out = Image.new('RGBA', (chain.width, height))
    for y in range(0, height, link.height):
        out.paste(link, (0, y))
    return out


def make_beam():
    """통나무 위로 솟은 고리 두 곳에서 화면 꼭대기까지 사슬을 올린다."""
    log = load('log')
    px = log.load()
    tops = [next(y for y in range(log.height) if px[x, y][3]) for x in range(log.width)]
    body_top = sorted(tops)[len(tops) // 2]
    groups = []
    for x in (x for x in range(log.width) if tops[x] < body_top - 2):
        if groups and x - groups[-1][-1] <= 1:
            groups[-1].append(x)
        else:
            groups.append([x])
    beam = Image.new('RGBA', (log.width, CEILING_H))
    strip = chain_strip(CEILING_H - log.height + min(tops) + 2)
    for group in groups:
        beam.paste(strip, (round(sum(group) / len(group)) - strip.width // 2, 0), strip)
    beam.alpha_composite(log, (0, CEILING_H - log.height))
    return beam


def make_pendulum():
    blade = load('blade')
    pendulum = Image.new('RGBA', (blade.width, PENDULUM_PIVOT * 2))
    blade_top = PENDULUM_PIVOT + PENDULUM_DROP - blade.height
    strip = chain_strip(blade_top - PENDULUM_PIVOT + 4)
    pendulum.paste(strip, ((blade.width - strip.width) // 2, PENDULUM_PIVOT), strip)
    pendulum.alpha_composite(blade, (0, blade_top))
    return pendulum


if __name__ == '__main__':
    save(pad(load('rock'), 42, 38), 'low_rock_big')
    # 쇠 장식이 없는 판자 안쪽 세 줄을 빼 돌과 같은 폭(42)으로 맞춘다. 둘은 판정 크기(low_size)를 함께 쓴다.
    save(drop_columns(load('crate'), (14, 22, 30)), 'low_crate_big')
    save(load('spikes'), 'spikes')
    save(load('barricade'), 'barricade')
    save(pad(load('boulder'), 40, 40), 'boulder')
    save(load('rubble'), 'rubble')
    save(make_beam(), 'beam')
    # 기둥 폭은 다른 스테이지와 같은 판정(HIGH_OBSTACLE_W 150)에 맞춰 양옆을 채운다. 위 40줄의 홈 파인 기둥 몸통을 반복한다.
    save(pad(extend_up(load('pillar'), 0, 40, CEILING_H), 75, CEILING_H), 'high_pillar_phase1')
    # 가로대가 67줄마다 있어 그 간격으로 반복한다.
    save(extend_up(load('portcullis'), 24, 91, CEILING_H), 'portcullis')
    save(make_pendulum(), 'pendulum')

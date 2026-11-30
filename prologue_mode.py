"""게임 시작 프롤로그. 완전한 모습의 주인공이 심연의 정점에서 최종보스(아직 정하지 않아 그림자로 그린다)와 싸우다
함정에 걸려 힘을 빼앗기고 그림자가 되어 쓰러진다. 끝나면 play_mode로 넘어가 동굴에서 깨어난다.
그림은 tools/make_prologue_art.py가 만든다."""
import math
import random

from pico2d import SDL_BUTTON_LEFT, SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDLK_ESCAPE, SDLK_RETURN, SDLK_SPACE, draw_rectangle

import config
import game_framework
import game_world
import play_mode
import record
from camera import Camera
from dialogues import PROLOGUE_DIALOGUES
from player import PlayerArt
from sprite import Effect, Strip, get_image
from ui import draw_overlay, draw_text, get_font, text_width

FOLDER = 'assets/prologue'
# 배경 그림의 바닥 윗면(룬 띠 바로 뒤)에 발이 닿는 높이
FLOOR_Y = 108
HERO_X = 430
# 배경의 어두운 기둥과 겹치면 검은 보스가 묻혀서 그 앞을 비켜 선다.
BOSS_X = 830

# 주인공은 스테이지 3(어둠에서 완전히 풀려난) 그림을 쓴다. 프롤로그에서만 쓰는 동작은 192px 캔버스에 발이 바닥에서 8px 위에 있다.
HERO_STAGE = 2
HERO_FRAME = 192
HERO_FOOT = 8
# (fps). 끝까지 재생한 뒤 마지막 프레임에 머문다.
HERO_OWN_FPS = {'kneel': 9, 'collapse': 8}
HERO_TREMBLE = 1.5
# 발도 자세에서 몸에 덮이는 금빛 실루엣이 깜박이는 빠르기
GLOW_PULSE = 9

# 보스 그림은 256px 캔버스다. 몸 중심이 캔버스 가운데보다 22px 오른쪽, 발이 바닥에서 6px 위에 있다.
BOSS_FRAME = 256
BOSS_BODY_X = 22
BOSS_FOOT = 6
# (fps, 반복을 시작할 프레임). 반복하지 않는 동작은 None이고 마지막 프레임에 머문다.
BOSS_ANIMS = {'idle': (8, 0), 'walk': (9, 0), 'lunge': (1, None), 'slash': (18, None), 'block': (16, None),
              'cast': (12, None), 'laugh': (10, 3)}
# cast 마지막 자세에서 앞으로 뻗은 손의 자리(몸 중심 기준)
BOSS_HAND = (-66, 122)

# 화면 위아래를 가리는 영화식 검은 띠. 아래 띠에 대사를 쓴다.
TOP_BAR = 28
BOTTOM_BAR = 76
BAR_TIME = 0.8
OPEN_FADE_TIME = 1.2
CAPTION = '그날, 심연의 정점에서'
CAPTION_TIME = 3.0
CAPTION_SIZE = 36
CAPTION_Y = 430
CAPTION_COLOR = (236, 226, 240)
SHADOW_COLOR = (14, 8, 18)

NAME_X = 56
TEXT_X = 190
TEXT_W = config.SCREEN_W - TEXT_X - 60
TEXT_SIZE = 24
ROW_GAP = 30
TYPE_TIME = 0.04
SLOW_TYPE_TIME = 0.085
# 최종보스는 아직 정하지 않아 이름을 가린다.
SPEAKERS = {'최종보스': ('???', (196, 150, 255)), '주인공': ('검사', (255, 214, 90))}
TEXT_COLOR = (245, 241, 232)
HINT_COLOR = (150, 140, 170)
HINT_SIZE = 18
NEXT_MARK_BLINK = 3

# 대시 한 번의 시간과 잔상이 남아 있는 시간, 잔상의 처음 불투명도
DASH_TIME = 0.13
GHOST_TIME = 0.2
GHOST_OPACITY = 0.45
# 대시로 부딪힌 뒤 칼을 맞댄 채 버티는 시간
CLASH_HOLD = 0.22
# 공중에서 부딪히는 발 높이, 뛰어오르는 시간, 떨어지는 시간, 떨어지기 시작해 서로 지나칠 때까지의 시간
AIR_Y = 230
AIR_RISE_TIME = 0.3
AIR_FALL_TIME = 0.45
AIR_CROSS_TIME = 0.1
# clash의 단계마다 (흰 번쩍임, 멈춤 시간, 흔들림 시간, 흔들림 폭)
CLASH_LEVELS = ((0.3, 0.06, 0.25, 7), (0.55, 0.1, 0.4, 12), (0.85, 0.2, 0.7, 18))

EMBER_RATE = 10
SMOKE_RATE = 16
FLASH_DECAY = 2.5
# 주인공의 빛을 빨아들이는 시간과 그동안 흩날리는 빛 알갱이의 수(초당)
DRAIN_TIME = 3.6
MOTE_RATE = 70
END_FADE_TIME = 2.6

camera = None
hero = None
boss = None
seal = None
steps = None
wait = 0
line = None
time = 0
freeze = 0
flash = None
flash_opacity = 0
fade = 1
fade_speed = 0
drain_time = None
ember_timer = 0
smoke_timer = 0
mote_timer = 0


EASES = {'out': lambda t: 1 - (1 - t) ** 2, 'in': lambda t: t * t, 'linear': lambda t: t}


class Actor:
    """바닥 위 y 높이에 발이 닿는 등장인물. play로 동작을 바꾸고, move로 정한 시간 동안 옮긴다.
    dash로 옮기는 동안에는 지나온 자리에 잔상을 남긴다."""
    # 대시 빛줄기의 (그림, 발에서 잰 높이, 두께)
    STREAK = None

    def __init__(self, x):
        self.x = x
        self.y = 0
        self.anim = 'idle'
        self.time = 0
        self.flip = False
        self.opacity = 1
        self.from_x = self.to_x = x
        self.from_y = self.to_y = 0
        self.move_time = self.move_total = 0
        self.ease = self.y_ease = 'out'
        self.then = None
        self.dashing = False
        # 잔상마다 [x, y, 동작, 동작 시간, 좌우 반전, 남은 시간]
        self.ghosts = []

    def play(self, anim):
        self.anim = anim
        self.time = 0

    def move(self, x, duration, y=None, then=None, ease='out', y_ease=None):
        """ease가 'out'이면 빠르게 미끄러지다 멈추고, 'linear'면 걷듯이 같은 빠르기로, 'in'이면 점점 빨라진다.
        y_ease를 따로 주면 높이에만 쓴다. then이 있으면 다 옮긴 뒤 그 동작으로 바꾼다."""
        self.from_x, self.to_x = self.x, x
        self.from_y, self.to_y = self.y, self.y if y is None else y
        self.move_time, self.move_total = 0, duration
        self.ease, self.y_ease = ease, y_ease or ease
        self.then = then

    def update(self, dt):
        self.time += dt
        for ghost in self.ghosts:
            ghost[5] -= dt
        self.ghosts = [ghost for ghost in self.ghosts if ghost[5] > 0]
        if self.move_time < self.move_total:
            self.move_time = min(self.move_total, self.move_time + dt)
            t = self.move_time / self.move_total
            self.x = self.from_x + (self.to_x - self.from_x) * EASES[self.ease](t)
            self.y = self.from_y + (self.to_y - self.from_y) * EASES[self.y_ease](t)
            if self.dashing:
                self.ghosts.append([self.x, self.y, self.anim, self.time, self.flip, GHOST_TIME])
            if self.move_time == self.move_total:
                self.dashing = False
                if self.then:
                    self.play(self.then)

    def draw(self, camera):
        for x, y, anim, time, flip, left in self.ghosts:
            self.draw_pose(anim, time, x - camera.x, FLOOR_Y + y - camera.y, flip, GHOST_OPACITY * left / GHOST_TIME)
        self.draw_body(self.x - camera.x, FLOOR_Y + self.y - camera.y)


class Hero(Actor):
    STREAK = ('streak_gold', 52, 8)

    def __init__(self):
        super().__init__(HERO_X)
        self.art = PlayerArt(HERO_STAGE)
        self.own = {name: (Strip(f'{FOLDER}/hero_{name}.png', HERO_FRAME, 1), Strip(f'{FOLDER}/hero_{name}_shadow.png', HERO_FRAME, 1))
                    for name in HERO_OWN_FPS}
        self.glow = False
        self.tremble = False
        # 그림자로 물든 정도(0~1). 빛을 빼앗기는 동안 늘어난다.
        self.shadow = 0

    def draw_pose(self, anim, time, x, y, flip, opacity):
        self.art.draw(anim, time, x, y, opacity, flip)

    def draw_body(self, x, y):
        if self.tremble:
            x += random.uniform(-HERO_TREMBLE, HERO_TREMBLE)
        if self.anim in self.own:
            color, dark = self.own[self.anim]
            frame = min(int(self.time * HERO_OWN_FPS[self.anim]), color.count - 1)
            center_y = y + HERO_FRAME / 2 - HERO_FOOT
            if self.shadow < 1:
                color.draw(frame, x, center_y)
            if self.shadow > 0:
                dark.draw(frame, x, center_y, self.shadow)
            return
        self.draw_pose(self.anim, self.time, x, y, self.flip, 1)
        if self.glow:
            self.art.draw_glow(self.anim, self.time, x, y, 0.2 + 0.15 * math.sin(self.time * GLOW_PULSE), self.flip, None)


class Boss(Actor):
    STREAK = ('streak_violet', 84, 12)

    def __init__(self):
        super().__init__(BOSS_X)
        self.strips = {name: Strip(f'{FOLDER}/boss_{name}.png', BOSS_FRAME, 1) for name in BOSS_ANIMS}

    def hand(self):
        return self.x + BOSS_HAND[0], FLOOR_Y + BOSS_HAND[1]

    def draw_pose(self, anim, time, x, y, flip, opacity):
        strip = self.strips[anim]
        fps, loop_from = BOSS_ANIMS[anim]
        frame = int(time * fps)
        if loop_from is None:
            frame = min(frame, strip.count - 1)
        elif frame >= strip.count:
            frame = loop_from + (frame - loop_from) % (strip.count - loop_from)
        body_x = BOSS_BODY_X if flip else -BOSS_BODY_X
        strip.draw(frame, x + body_x, y + BOSS_FRAME / 2 - BOSS_FOOT, opacity, flip)

    def draw_body(self, x, y):
        self.draw_pose(self.anim, self.time, x, y, self.flip, self.opacity)


class Streak:
    """대시가 지나간 자리에 남는 빛줄기. 대시하는 동안 actor를 따라 늘어나고, 멈추면 가늘어지며 사라진다."""
    FADE_TIME = 0.3

    def __init__(self, actor):
        name, self.height, self.thickness = actor.STREAK
        self.image = get_image(f'{FOLDER}/{name}.png')
        self.actor = actor
        self.start = self.end = self.center()
        self.growing = True
        self.age = 0

    def center(self):
        return self.actor.x, FLOOR_Y + self.actor.y + self.height

    def update(self, dt):
        # 옅어지는 동안 같은 인물이 다시 대시해도 이 빛줄기는 따라가지 않는다.
        if self.growing and self.actor.dashing:
            self.end = self.center()
            return
        self.growing = False
        self.age += dt
        if self.age >= self.FADE_TIME:
            game_world.remove_object(self)

    def draw(self, camera):
        (x0, y0), (x1, y1) = self.start, self.end
        length = math.hypot(x1 - x0, y1 - y0)
        if length < 1:
            return
        t = self.age / self.FADE_TIME
        self.image.opacify(1 - t)
        self.image.composite_draw(math.atan2(y1 - y0, x1 - x0), '', (x0 + x1) / 2 - camera.x, (y0 + y1) / 2 - camera.y,
                                  length, self.thickness * (1 - t / 2))
        self.image.opacify(1)


class Backdrop:
    def __init__(self):
        self.image = get_image(f'{FOLDER}/bg.png')

    def update(self, dt):
        pass

    def draw(self, camera):
        self.image.draw_to_origin(-camera.x, -camera.y, config.SCREEN_W, config.SCREEN_H)


class Seal:
    """함정이 발동하면 주인공 발밑에 열리는 보랏빛 진. 빛을 다 빼앗은 뒤 닫힌다."""
    PULSE = 5
    SCALE = 2
    FADE_TIME = 0.5

    def __init__(self):
        self.image = get_image(f'{FOLDER}/seal.png')
        self.x = 0
        self.opacity = 0
        self.target = 0
        self.time = 0

    def update(self, dt):
        self.time += dt
        step = dt / self.FADE_TIME
        self.opacity = min(self.target, self.opacity + step) if self.opacity < self.target else max(self.target, self.opacity - step)

    def draw(self, camera):
        if self.opacity <= 0:
            return
        self.image.opacify(self.opacity * (0.75 + 0.25 * math.sin(self.time * self.PULSE)))
        self.image.draw(self.x - camera.x, FLOOR_Y - camera.y, self.image.w * self.SCALE, self.image.h * self.SCALE)
        self.image.opacify(1)


class Particle:
    """곧게 날아가며 옅어지는 점. 불티와 그림자 연기에 쓴다."""

    def __init__(self, name, x, y, vx, vy, life, size):
        self.image = get_image(f'{FOLDER}/{name}.png')
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.life = life
        self.size = size
        self.age = 0

    def update(self, dt):
        self.age += dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.age >= self.life:
            game_world.remove_object(self)

    def draw(self, camera):
        t = self.age / self.life
        # 생겨날 때 갑자기 튀지 않게 처음 20% 동안 짙어지고, 그 뒤로 옅어진다.
        self.image.opacify(min(1, t / 0.2) * (1 - t))
        self.image.draw(self.x - camera.x, self.y - camera.y, self.size, self.size)
        self.image.opacify(1)


class Mote:
    """주인공 몸에서 빠져나와 보스의 손으로 휘어 날아가는 빛 알갱이."""

    def __init__(self, start, end, life, size):
        self.image = get_image(f'{FOLDER}/mote.png')
        self.start, self.end = start, end
        # 위로 솟았다가 손으로 빨려 들어가도록 두 점 사이 위쪽을 거친다.
        self.control = ((start[0] + end[0]) / 2 + random.uniform(-50, 50), max(start[1], end[1]) + random.uniform(30, 110))
        self.life = life
        self.size = size
        self.age = 0

    def update(self, dt):
        self.age += dt
        if self.age >= self.life:
            game_world.remove_object(self)

    def draw(self, camera):
        t = min(1, self.age / self.life)
        # 끝으로 갈수록 빨라져 손에 빨려 들어간다.
        u = t * t
        x = (1 - u) ** 2 * self.start[0] + 2 * (1 - u) * u * self.control[0] + u * u * self.end[0]
        y = (1 - u) ** 2 * self.start[1] + 2 * (1 - u) * u * self.control[1] + u * u * self.end[1]
        size = self.size * (1 - 0.6 * u)
        self.image.opacify(min(1, t / 0.15))
        self.image.draw(x - camera.x, y - camera.y, size, size)
        self.image.opacify(1)


def wrap(text):
    font = get_font(TEXT_SIZE)
    rows = ['']
    for word in text.split(' '):
        joined = f'{rows[-1]} {word}' if rows[-1] else word
        if text_width(font, joined) <= TEXT_W:
            rows[-1] = joined
        else:
            rows.append(word)
    return rows


class Line:
    """아래 띠에 한 글자씩 나타나는 대사 한 줄. 다 나온 뒤 넘기면 done이 된다."""

    def __init__(self, index, type_time=TYPE_TIME):
        data = PROLOGUE_DIALOGUES[index]
        self.name, self.color = SPEAKERS[data['speaker']]
        self.rows = wrap(data['text'])
        self.length = sum(len(row) for row in self.rows)
        self.type_time = type_time
        self.shown = 0
        self.done = False

    def update(self, dt):
        self.shown = min(self.length, self.shown + dt / self.type_time)

    def confirm(self):
        if self.shown < self.length:
            self.shown = self.length
        else:
            self.done = True

    def draw(self):
        mid = BOTTOM_BAR / 2
        draw_text(TEXT_SIZE, NAME_X, mid, self.name, self.color, bold=True)
        top = mid + ROW_GAP * (len(self.rows) - 1) / 2
        left = int(self.shown)
        for i, row in enumerate(self.rows):
            if left <= 0:
                break
            draw_text(TEXT_SIZE, TEXT_X, top - i * ROW_GAP, row[:left], TEXT_COLOR)
            left -= len(row)
        if self.shown >= self.length and int(time * NEXT_MARK_BLINK) % 2 == 0:
            draw_text(TEXT_SIZE, config.SCREEN_W - 40, mid - ROW_GAP / 2, '▼', HINT_COLOR, align=0.5)


def add_effect(name, x, y, center=False, **kwargs):
    effect = Effect(name, x, y, **kwargs)
    if center:
        # 불꽃 시트의 기준점은 프레임 아래쪽에 있어서, 기준점 대신 프레임 가운데가 칼이 맞닿는 점에 오게 내린다.
        effect.y -= (effect.pivot[1] - effect.frames[0]['frame']['h'] / 2) * effect.scale
    game_world.add_object(effect, game_world.LAYER_EFFECT)


def set_flash(name, opacity):
    global flash, flash_opacity
    flash = f'assets/{name}.png'
    flash_opacity = opacity


def hit_stop(duration):
    global freeze
    freeze = duration


def clash(x, y, level=0):
    """두 칼이 맞부딪힌다. level 0은 짧은 주고받기, 1은 대시끼리의 충돌, 2는 화면 전체에 집중선이 터지는 결정타다."""
    brightness, stop, shake_time, shake_amp = CLASH_LEVELS[level]
    add_effect('parry', x, y, center=True)
    if level >= 1:
        add_effect('crit-hit', x, y, center=True)
    if level == 2:
        add_effect('impact-frame', config.SCREEN_W / 2, config.SCREEN_H / 2, speed=config.IMPACT_FRAME_SPEED, scale=config.IMPACT_FRAME_SCALE)
    set_flash('ui/white', brightness)
    hit_stop(stop)
    camera.shake(shake_time, shake_amp)


def dash(actor, x, anim, y=None, duration=None, ease='out', y_ease=None):
    """잔상과 빛줄기를 남기며 순식간에 옮긴다."""
    actor.play(anim)
    actor.move(x, duration or DASH_TIME, y=y, ease=ease, y_ease=y_ease)
    actor.dashing = True
    game_world.add_object(Streak(actor), game_world.LAYER_BACKGROUND)


def burst_smoke(x, count, height):
    for _ in range(count):
        add_smoke(x + random.uniform(-40, 40), FLOOR_Y + random.uniform(0, height), speed=random.uniform(60, 140))


def add_smoke(x, y, speed=None):
    angle = random.uniform(0.3, math.pi - 0.3)
    speed = speed or random.uniform(20, 50)
    particle = Particle('smoke', x, y, math.cos(angle) * speed, math.sin(angle) * speed, random.uniform(1.0, 1.8), random.uniform(14, 26))
    game_world.add_object(particle, game_world.LAYER_BACKGROUND)


def fight():
    # 두 사람이 한꺼번에 달려든다. 주인공은 칼을 뒤로 끌며 달리다 맞닿기 직전에 앞으로 뽑아 벤다.
    hero.play('dash')
    hero.move(585, 0.3)
    boss.play('lunge')
    boss.move(745, 0.3)
    yield 0.22
    hero.play('slash')
    yield 0.08
    clash(655, FLOOR_Y + 86, 1)
    hero.move(560, 0.25)
    boss.move(770, 0.25)
    yield 0.35
    # 짧게 세 번 주고받는다.
    hero.play('guard_high')
    boss.play('slash')
    yield 0.12
    clash(hero.x + 60, FLOOR_Y + 112)
    yield 0.24
    hero.play('slash')
    hero.move(585, 0.12)
    boss.play('block')
    yield 0.1
    clash(boss.x - 85, FLOOR_Y + 100)
    yield 0.26
    hero.play('guard_mid')
    boss.play('slash')
    boss.move(752, 0.1)
    yield 0.12
    clash(hero.x + 48, FLOOR_Y + 104)
    yield 0.22
    yield from dash_clashes()
    # 주인공이 낮게 웅크려 빛을 모았다가 단숨에 발도해 벤다. 보스가 칼을 가로로 세워 받아 낸다.
    hero.play('charge')
    hero.glow = True
    yield 1.2
    hero.play('cut')
    hero.glow = False
    hero.move(boss.x - 150, 0.1)
    boss.play('block')
    yield 0.1
    clash(boss.x - 90, FLOOR_Y + 124, 2)
    burst_smoke(boss.x, 14, 150)
    hero.move(520, 0.5)
    boss.move(boss.x + 40, 0.5)
    yield 1.0


def dash_clashes():
    """둘이 대시로 엇갈리며 왼쪽, 오른쪽, 가운데, 공중에서 차례로 칼을 맞받아친다."""
    # 왼쪽: 주인공이 뒤로 빠지고, 보스가 대시로 쫓아와 왼쪽 끝에서 부딪힌다.
    dash(hero, 230, 'guard_mid')
    yield 0.08
    dash(boss, 400, 'lunge')
    yield DASH_TIME
    clash(hero.x + 62, FLOOR_Y + 98, 1)
    yield CLASH_HOLD
    # 오른쪽: 주인공이 보스를 스쳐 지나 오른쪽 끝으로 빠지고, 서로 돌아서서 보스가 다시 쫓아온다.
    dash(hero, 1060, 'dash')
    yield DASH_TIME
    hero.flip = True
    hero.play('guard_mid')
    boss.flip = True
    dash(boss, 900, 'lunge')
    yield DASH_TIME
    clash(hero.x - 62, FLOOR_Y + 98, 1)
    yield CLASH_HOLD
    # 가운데: 양 끝으로 밀려났다가 동시에 달려들어 화면 가운데서 부딪힌다.
    hero.move(1160, 0.25)
    boss.move(420, 0.25)
    yield 0.35
    dash(hero, 700, 'dash')
    dash(boss, 565, 'lunge')
    yield DASH_TIME - 0.06
    hero.play('slash')
    yield 0.06
    clash(636, FLOOR_Y + 92, 1)
    yield CLASH_HOLD
    # 공중: 함께 뛰어올라 정점에서 부딪힌 뒤 엇갈려 떨어지며, 처음 자리로 돌아와 다시 마주 본다.
    dash(hero, 690, 'rise', y=AIR_Y, duration=AIR_RISE_TIME, ease='linear', y_ease='out')
    dash(boss, 590, 'block', y=AIR_Y, duration=AIR_RISE_TIME, ease='linear', y_ease='out')
    # 보스의 베기는 3번째 프레임, 주인공의 베기는 2번째 프레임에서 칼이 앞으로 나온다.
    yield AIR_RISE_TIME - 0.11
    boss.play('slash')
    yield 0.05
    hero.play('slash')
    yield 0.06
    clash(640, FLOOR_Y + AIR_Y + 80, 1)
    hero.play('fall')
    hero.move(HERO_X + 40, AIR_FALL_TIME, y=0, ease='linear', y_ease='in')
    boss.play('idle')
    boss.move(BOSS_X - 40, AIR_FALL_TIME, y=0, ease='linear', y_ease='in')
    # 서로 지나친 뒤에 돌아서서 마주 본다.
    yield AIR_CROSS_TIME
    hero.flip = False
    boss.flip = False
    yield AIR_FALL_TIME - AIR_CROSS_TIME
    camera.shake(0.25, 6)
    hero.play('guard_mid')
    yield 0.7


def trap():
    # 보스가 손을 뻗자 주인공 발밑에 숨겨 둔 진이 열린다.
    boss.play('cast')
    yield 0.6
    seal.x = hero.x
    seal.target = 1
    set_flash('prologue/violet', 0.6)
    add_effect('implosion', hero.x, FLOOR_Y + 50)
    add_effect('back-portal-burst', hero.x, FLOOR_Y + 20)
    burst_smoke(hero.x, 18, 90)
    camera.shake(0.8, 12)
    hit_stop(0.12)
    hero.play('kneel')
    hero.tremble = True
    yield 1.3


def drain():
    global drain_time
    boss.play('cast')
    yield 0.5
    drain_time = 0
    camera.shake(DRAIN_TIME, 4)
    yield DRAIN_TIME
    drain_time = None
    hero.shadow = 1
    hero.tremble = False
    seal.target = 0
    x, y = boss.hand()
    set_flash('ui/white', 0.9)
    add_effect('implosion', x, y)
    burst_smoke(boss.x, 24, 160)
    camera.shake(0.7, 16)
    hit_stop(0.15)
    boss.play('laugh')
    yield 0.6


def script():
    """프롤로그 순서. 숫자는 그만큼 기다리고, Line은 대사를 넘길 때까지 기다린다."""
    yield CAPTION_TIME
    # 대치
    yield Line(0)
    yield Line(1)
    yield Line(2)
    burst_smoke(boss.x, 20, 160)
    camera.shake(0.5, 8)
    yield 0.5
    # 전투와 함정
    yield from fight()
    yield from trap()
    yield Line(3)
    boss.play('walk')
    boss.move(hero.x + 190, 2.6, then='idle', ease='linear')
    yield Line(4)
    # 힘을 빼앗겨 그림자로 추락한다.
    yield from drain()
    yield Line(5)
    boss.play('idle')
    hero.play('collapse')
    yield 0.4
    camera.shake(0.3, 6)
    yield 1.0
    yield Line(6, SLOW_TYPE_TIME)
    # 보스가 등을 돌려 떠나고 화면이 어두워진다.
    boss.flip = True
    boss.play('walk')
    boss.move(config.SCREEN_W + 200, 5, ease='linear')
    start_fade_out()
    yield END_FADE_TIME + 0.6


def start_fade_out():
    global fade_speed
    fade_speed = 1 / END_FADE_TIME


def init():
    global camera, hero, boss, seal, steps, wait, line, time, freeze, flash, flash_opacity, fade, fade_speed, drain_time
    global ember_timer, smoke_timer, mote_timer
    game_world.clear()
    camera = Camera()
    hero = Hero()
    boss = Boss()
    seal = Seal()
    game_world.add_object(Backdrop(), game_world.LAYER_BACKGROUND)
    game_world.add_object(seal, game_world.LAYER_BACKGROUND)
    game_world.add_object(boss, game_world.LAYER_PLAYER)
    game_world.add_object(hero, game_world.LAYER_PLAYER)
    steps = script()
    wait = 0
    line = None
    time = 0
    freeze = 0
    flash = None
    flash_opacity = 0
    fade = 1
    fade_speed = -1 / OPEN_FADE_TIME
    drain_time = None
    ember_timer = smoke_timer = mote_timer = 0
    advance()


def finish():
    play_mode.from_prologue = True
    record.data['prologue_seen'] = True
    record.save()
    game_framework.change_mode(play_mode)


def advance():
    global wait, line
    try:
        step = next(steps)
    except StopIteration:
        finish()
        return
    if isinstance(step, Line):
        line, wait = step, None
    else:
        line, wait = None, step


def handle_event(event):
    if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
        finish()
    elif line and ((event.type == SDL_KEYDOWN and event.key in (SDLK_SPACE, SDLK_RETURN))
                   or (event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT)):
        line.confirm()


def spawn_ambient(dt):
    global ember_timer, smoke_timer
    # 심연에서 불티가 바람을 타고 올라온다.
    ember_timer += dt * EMBER_RATE
    while ember_timer >= 1:
        ember_timer -= 1
        ember = Particle('ember', random.uniform(-100, config.SCREEN_W), random.uniform(0, FLOOR_Y + 120),
                         random.uniform(30, 80), random.uniform(25, 60), random.uniform(3, 6), random.choice((4, 6)))
        game_world.add_object(ember, game_world.LAYER_EFFECT)
    # 보스의 몸에서 그림자 연기가 피어오른다. 빛을 빼앗긴 주인공도 연기를 흘린다.
    smoke_timer += dt * SMOKE_RATE
    while smoke_timer >= 1:
        smoke_timer -= 1
        if boss.opacity > 0:
            add_smoke(boss.x + random.uniform(-35, 45), FLOOR_Y + boss.y + random.uniform(20, 150))
        if hero.shadow >= 1 and random.random() < 0.3:
            add_smoke(hero.x + random.uniform(-30, 30), FLOOR_Y + random.uniform(0, 40))


def spawn_motes(dt):
    global drain_time, mote_timer
    drain_time += dt
    hero.shadow = min(1, drain_time / DRAIN_TIME)
    end = boss.hand()
    mote_timer += dt * MOTE_RATE
    while mote_timer >= 1:
        mote_timer -= 1
        start = (hero.x + random.uniform(-35, 35), FLOOR_Y + random.uniform(5, 60))
        game_world.add_object(Mote(start, end, random.uniform(0.7, 1.1), random.uniform(6, 11)), game_world.LAYER_EFFECT)


def update(dt):
    global time, freeze, flash_opacity, fade, wait
    time += dt
    fade = min(1, max(0, fade + fade_speed * dt))
    flash_opacity = max(0, flash_opacity - FLASH_DECAY * dt)
    camera.update_shake(dt)
    if freeze > 0:
        freeze -= dt
        return
    spawn_ambient(dt)
    if drain_time is not None:
        spawn_motes(dt)
    # 화면이 어두워지기 시작하면 떠나는 보스도 연기처럼 옅어진다.
    if fade_speed > 0:
        boss.opacity = max(0, boss.opacity - dt / END_FADE_TIME)
    game_world.update(dt)
    if line:
        line.update(dt)
        if line.done:
            advance()
    else:
        wait -= dt
        if wait <= 0:
            advance()


def draw():
    game_world.render(camera)
    if flash and flash_opacity > 0:
        draw_overlay(flash, flash_opacity)
    bar = min(1, time / BAR_TIME)
    draw_rectangle(0, 0, config.SCREEN_W, BOTTOM_BAR * bar, 0, 0, 0, 255, True)
    draw_rectangle(0, config.SCREEN_H - TOP_BAR * bar, config.SCREEN_W, config.SCREEN_H, 0, 0, 0, 255, True)
    if time < CAPTION_TIME:
        # 글자는 투명하게 그릴 수 없어서, 어두운 하늘색에서 밝은색으로 바뀌며 떠올랐다가 대사 전에 다시 어두워진다.
        alpha = min(1, time / 0.8, (CAPTION_TIME - time) / 0.6)
        color = tuple(round(s + (c - s) * alpha) for s, c in zip(SHADOW_COLOR, CAPTION_COLOR))
        x = config.SCREEN_W / 2
        draw_text(CAPTION_SIZE, x + 2, CAPTION_Y - 2, CAPTION, SHADOW_COLOR, align=0.5)
        draw_text(CAPTION_SIZE, x, CAPTION_Y, CAPTION, color, align=0.5)
    if line:
        line.draw()
    draw_text(HINT_SIZE, config.SCREEN_W - 16, config.SCREEN_H - TOP_BAR / 2, 'SPACE 넘기기   ESC 건너뛰기', HINT_COLOR, align=1)
    if fade > 0:
        draw_overlay('assets/ui/black.png', fade)

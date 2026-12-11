"""스테이지 2 보스(균열의 마녀, 구미호 무녀)의 마법. 부채로 날리는 부적, 둘레를 돌다 날아가는 여우불,
바닥 소환진에서 튀어나와 덮치는 여우 정령, 바닥에 붙어 여우불 기둥을 올리는 부적 결계다."""
import math
import random

from pico2d import draw_rectangle

import config
import game_world
import sound
from monster import Monster
from sprite import Effect, OneShot, Strip, load_fx_sheet

TALISMAN_IMAGE = 'assets/monster/talisman.png'
TALISMAN_FRAME_W = 14
TALISMAN_FPS = 14
FOXFIRE_FX = 'foxfire-ball'
FOX_FRAME_W = 128
FOX_SCALE = 1.5
# 128x96 캔버스에서 발은 아래에서 4칸 위다. 발 위치에서 그림 가운데까지의 높이다.
FOX_CENTER_Y = (96 / 2 - 4) * FOX_SCALE
FOX_RUN_FPS = 12
# 덮치기 8프레임: 0~1 웅크림, 2~5 뛰어오름, 6~7 내려앉음. 뛰어오른 프레임마다 그림 속 몸이 이만큼(그림 px) 떠 있다.
FOX_POUNCE_RISE = (0, 0, 11, 17, 29, 35, 12, 0)
FOX_DEATH_FPS = 12
SEAL_GLOW_COLOR = (190, 110, 255)


def draw_comet(time, x, y, angle, scale):
    """꼬리를 끄는 여우불 덩이를 머리가 (x, y)에 오고 angle(라디안) 쪽으로 날아가게 돌려 그린다."""
    image, data = load_fx_sheet(FOXFIRE_FX)
    frames = data['frames']
    r = frames[int(time * 1000 / frames[0]['duration']) % len(frames)]['frame']
    px, py = data['meta']['pixelfx']['pivot']
    # 그림 가운데는 머리(기준점)에서 이만큼 떨어져 있고, 머리를 축으로 함께 돈다.
    dx, dy = (r['w'] / 2 - px) * scale, (py - r['h'] / 2) * scale
    cos, sin = math.cos(angle), math.sin(angle)
    image.clip_composite_draw(r['x'], image.h - r['y'] - r['h'], r['w'], r['h'], angle, '',
                              x + dx * cos - dy * sin, y + dx * sin + dy * cos, r['w'] * scale, r['h'] * scale)


def in_arena(witch, x, y, margin=80):
    camera = witch.player.camera
    return camera.base_x - margin <= x <= witch.arena_right() + margin and config.GROUND_TOP - 20 <= y <= camera.y + config.SCREEN_H + margin


class Talisman:
    """마녀가 부채를 휘둘러 날리는 붉은 부적. 펄럭이며 곧게 날아가 닿으면 다치고, 베면 찢어져 사라진다."""

    def __init__(self, witch, x, y, angle):
        self.witch = witch
        self.player = witch.player
        self.x = x
        self.y = y
        self.vx = math.cos(angle) * config.WITCH_TALISMAN_SPEED
        self.vy = math.sin(angle) * config.WITCH_TALISMAN_SPEED
        self.time = random.uniform(0, 1)
        self.strip = Strip(TALISMAN_IMAGE, TALISMAN_FRAME_W, config.WITCH_TALISMAN_SCALE)
        game_world.add_object(self, game_world.LAYER_EFFECT)
        game_world.add_collision_pair('player:bullet', None, self)
        game_world.add_collision_pair('sword:bullet', None, self)

    def update(self, dt):
        # 불릿 타임에는 탄막이 멈춘다 (CT-3).
        if self.player.bullet_target:
            return
        self.time += dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if not in_arena(self.witch, self.x, self.y):
            game_world.remove_object(self)

    def draw(self, camera):
        self.strip.draw(int(self.time * TALISMAN_FPS) % self.strip.count, self.x - camera.x, self.y - camera.y)

    def get_bb(self):
        half = config.WITCH_TALISMAN_SIZE / 2
        return self.x - half, self.y - half, self.x + half, self.y + half

    def handle_collision(self, group, other):
        if group == 'sword:bullet':
            game_world.remove_object(self)
            game_world.add_object(Effect('hit-spark', self.x, self.y, scale=1.5), game_world.LAYER_EFFECT)
            sound.play_at('hit', self.x, self.player.camera, 0.6)


class Foxfire:
    """여우불. 마녀 둘레를 돌다가 launch_at초에 플레이어를 향해 날아가고, 처음 잠깐은 플레이어 쪽으로 휜다. 베면 꺼진다."""

    def __init__(self, witch, index, count, launch_at):
        self.witch = witch
        self.player = witch.player
        self.angle = 2 * math.pi * index / count
        self.timer = launch_at
        self.state = 'orbit'
        self.time = random.uniform(0, 1)
        self.vx = self.vy = 0
        self.home_timer = 0
        self.x, self.y = self.orbit_pos()
        game_world.add_object(self, game_world.LAYER_EFFECT)
        game_world.add_collision_pair('player:bullet', None, self)
        game_world.add_collision_pair('sword:bullet', None, self)

    def orbit_pos(self):
        witch = self.witch
        r = config.WITCH_FOXFIRE_ORBIT_R
        return witch.x + r * math.cos(self.angle), witch.y + witch.H / 2 + 0.6 * r * math.sin(self.angle)

    def target(self):
        return self.player.x, self.player.y + config.PLAYER_H / 2

    def update(self, dt):
        if self.player.bullet_target:
            return
        self.time += dt
        if self.state == 'orbit':
            self.angle += config.WITCH_FOXFIRE_ORBIT_SPEED * dt
            self.x, self.y = self.orbit_pos()
            self.timer -= dt
            if self.timer <= 0:
                tx, ty = self.target()
                length = math.hypot(tx - self.x, ty - self.y) or 1
                self.vx = (tx - self.x) / length * config.WITCH_FOXFIRE_SPEED
                self.vy = (ty - self.y) / length * config.WITCH_FOXFIRE_SPEED
                self.home_timer = config.WITCH_FOXFIRE_HOMING
                self.state = 'fly'
                sound.play_at('plasma_shot', self.x, self.player.camera, 0.6)
            return
        if self.home_timer > 0:
            self.home_timer -= dt
            tx, ty = self.target()
            want = math.atan2(ty - self.y, tx - self.x)
            now = math.atan2(self.vy, self.vx)
            turn = (want - now + math.pi) % (2 * math.pi) - math.pi
            now += max(-1, min(1, turn)) * config.WITCH_FOXFIRE_TURN * dt
            self.vx = math.cos(now) * config.WITCH_FOXFIRE_SPEED
            self.vy = math.sin(now) * config.WITCH_FOXFIRE_SPEED
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.y < config.GROUND_TOP:
            self.burst()
        elif not in_arena(self.witch, self.x, self.y):
            game_world.remove_object(self)

    def burst(self):
        game_world.remove_object(self)
        game_world.add_object(Effect('foxfire-burst', self.x, self.y - 20, speed=2, scale=1), game_world.LAYER_EFFECT)
        sound.play_at('magic_burst', self.x, self.player.camera, 0.6)

    def draw(self, camera):
        # 도는 동안은 도는 쪽으로, 날아가는 동안은 날아가는 쪽으로 꼬리를 끈다.
        angle = self.angle + math.pi / 2 if self.state == 'orbit' else math.atan2(self.vy, self.vx)
        draw_comet(self.time, self.x - camera.x, self.y - camera.y, angle, config.WITCH_FOXFIRE_SCALE)

    def get_bb(self):
        half = config.WITCH_FOXFIRE_SIZE / 2
        return self.x - half, self.y - half, self.x + half, self.y + half

    def handle_collision(self, group, other):
        if group == 'sword:bullet':
            self.burst()


class FoxSummon:
    """바닥에 여우 소환진이 그려지고, 진에서 빛기둥이 솟을 때 여우 정령이 튀어나온다."""

    def __init__(self, witch, x):
        self.witch = witch
        self.x = x
        self.timer = config.WITCH_SUMMON_DELAY
        game_world.add_object(Effect('fox-summon-circle', x, config.GROUND_TOP, speed=config.WITCH_SUMMON_FX_SPEED), game_world.LAYER_BACKGROUND)
        game_world.add_object(self, game_world.LAYER_EFFECT)

    def update(self, dt):
        if self.witch.player.bullet_target:
            return
        self.timer -= dt
        if self.timer <= 0:
            game_world.remove_object(self)
            self.witch.add_minion(SpiritFox(self.x, self.witch))

    def draw(self, camera):
        pass


class SpiritFox(Monster):
    """마녀가 불러낸 여우 정령. 소환진에서 피어올라 플레이어에게 달려가고, 가까워지면 웅크렸다가 덮친다.
    한 번 베면 흩어지고, 오래 버티면 저절로 사라진다."""
    KILL_SOUND = 'kill_spirit'
    GOLD = config.SPIRIT_FOX_GOLD
    DASH_BONUS = 0
    AIRBORNE = False

    def __init__(self, x, witch):
        super().__init__(x, config.GROUND_TOP, witch.player)
        self.witch = witch
        self.state = 'emerge'
        self.timer = config.SPIRIT_FOX_EMERGE_TIME
        self.time = 0
        self.life = config.SPIRIT_FOX_LIFE
        self.cooldown = 0
        self.vx = 0
        self.facing = 1 if self.player.x > x else -1
        self.run = Strip('assets/monster/spirit_fox_run.png', FOX_FRAME_W, FOX_SCALE)
        self.pounce = Strip('assets/monster/spirit_fox_pounce.png', FOX_FRAME_W, FOX_SCALE)
        game_world.add_object(self, game_world.LAYER_MONSTER)

    def join_fight(self):
        """다 피어오른 뒤에야 닿거나 벨 수 있다."""
        for group in ('player:monster', 'sword:monster', 'shard:monster'):
            game_world.add_collision_pair(group, None, self)

    def enter(self, state, timer=0):
        self.state = state
        self.timer = timer
        self.time = 0

    def update(self, dt):
        if self.player.bullet_target:
            return
        self.time += dt
        self.life -= dt
        if self.life <= 0 and self.state in ('run', 'emerge'):
            self.vanish()
            return
        self.timer -= dt
        if self.state == 'emerge':
            if self.timer <= 0:
                self.join_fight()
                self.enter('run')
        elif self.state == 'run':
            self.cooldown -= dt
            self.facing = 1 if self.player.x > self.x else -1
            gap = abs(self.player.x - self.x)
            if gap <= config.SPIRIT_FOX_POUNCE_RANGE and self.cooldown <= 0:
                self.enter('crouch', config.SPIRIT_FOX_CROUCH_TIME)
            elif gap > 20:
                self.x += self.facing * config.SPIRIT_FOX_SPEED * dt
        elif self.state == 'crouch':
            if self.timer <= 0:
                self.vx = self.facing * config.SPIRIT_FOX_LEAP_SPEED
                sound.play_at('fox_pounce', self.x, self.player.camera)
                self.enter('leap', config.SPIRIT_FOX_LEAP_TIME)
        elif self.state == 'leap':
            self.x += self.vx * dt
            if self.timer <= 0:
                self.enter('land', config.SPIRIT_FOX_LAND_TIME)
        elif self.timer <= 0:
            self.cooldown = config.SPIRIT_FOX_POUNCE_COOLDOWN
            self.enter('run')
        half = config.SPIRIT_FOX_W / 2
        self.x = max(self.player.camera.base_x + half, min(self.x, self.witch.arena_right() - half))

    def pounce_frame(self):
        if self.state == 'crouch':
            return min(1, int(self.time / config.SPIRIT_FOX_CROUCH_TIME * 2))
        if self.state == 'leap':
            return 2 + min(3, int(self.time / config.SPIRIT_FOX_LEAP_TIME * 4))
        return 6 + min(1, int(self.time / config.SPIRIT_FOX_LAND_TIME * 2))

    def draw(self, camera):
        x, y = self.x - camera.x, self.y + FOX_CENTER_Y - camera.y
        flip = self.facing > 0
        if self.state in ('emerge', 'run'):
            opacity = min(1, self.time / config.SPIRIT_FOX_EMERGE_TIME) if self.state == 'emerge' else 1
            self.run.draw(int(self.time * FOX_RUN_FPS) % self.run.count, x, y, opacity, flip)
        else:
            self.pounce.draw(self.pounce_frame(), x, y, flip=flip)

    def get_bb(self):
        rise = FOX_POUNCE_RISE[self.pounce_frame()] * FOX_SCALE if self.state in ('crouch', 'leap', 'land') else 0
        half = config.SPIRIT_FOX_W / 2
        return self.x - half, self.y + rise, self.x + half, self.y + rise + config.SPIRIT_FOX_H

    def dash_y(self):
        return self.y

    def make_death(self):
        strip = Strip('assets/monster/spirit_fox_death.png', FOX_FRAME_W, FOX_SCALE)
        return OneShot(strip, FOX_DEATH_FPS, self.x, self.y + FOX_CENTER_Y, flip=self.facing > 0)

    def vanish(self):
        """베이지 않고 사라진다. 골드는 주지 않는다."""
        self.dead = True
        self.die()


class TalismanSeal:
    """부적 결계. 마녀가 던진 부적이 바닥에 붙어 깜빡이다가 그 자리에서 보랏빛 여우불 기둥이 솟는다."""

    def __init__(self, witch, x):
        self.witch = witch
        self.x = x
        self.timer = config.WITCH_SEAL_WARNING
        self.erupted = False
        self.strip = Strip(TALISMAN_IMAGE, TALISMAN_FRAME_W, config.WITCH_TALISMAN_SCALE)
        game_world.add_object(self, game_world.LAYER_WARNING)

    def update(self, dt):
        if self.witch.player.bullet_target:
            return
        self.timer -= dt
        # 기둥 이펙트는 바닥이 갈라지며 빛난 뒤에 솟으므로 그만큼 먼저 띄운다.
        if not self.erupted and self.timer <= config.WITCH_SEAL_ERUPT:
            self.erupted = True
            game_world.add_object(Effect('foxfire-pillar', self.x, config.GROUND_TOP), game_world.LAYER_EFFECT)
        if self.timer <= 0:
            self.witch.seal_strike(self.x)
            game_world.remove_object(self)

    def draw(self, camera):
        half = config.WITCH_SEAL_W / 2
        bottom = config.GROUND_TOP - 8 - camera.y
        # 터질 때가 가까울수록 빨리 깜빡인다.
        blink = int(self.timer * (8 if self.timer > 0.4 else 20)) % 2
        if blink:
            draw_rectangle(self.x - half - camera.x, bottom, self.x + half - camera.x, bottom + 8, *SEAL_GLOW_COLOR, 255, True)
        self.strip.draw(0, self.x - camera.x, config.GROUND_TOP + 14 - camera.y)

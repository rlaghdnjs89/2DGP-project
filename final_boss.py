"""최종 보스 '빛을 삼킨 검사'. 프롤로그에서 주인공의 빛을 빼앗아 간 그림자 검사다.

스테이지 3 보스(심연의 집행자)를 쓰러뜨리면 AbyssRoute.start_final이 심연의 옥좌에 부른다(chunk_manager.spawn_abyss_route).
- 등장: 플레이어의 독백 → 옥좌에 그림자가 서서히 생겨나 본모습이 드러남 → 암전 → 옥좌에서 일어나 싸울 자리로 내려섬
        → 칼을 바닥에 내리꽂으면 화로가 붉게 붙고 배경이 결전장으로 바뀜 → 두 검사의 대화 → 전투
- 전투: 플레이어의 기술을 닮은 베기 연격, 참격, 초속발도, 방어막. HP가 FINAL_DUEL_HP 아래로 내려가면 잔상 섬광전(FlashDuel)을 건다.
- 처치: 두 검사가 화면 양 끝에서 참격의 기를 모아 날리고, 부딪힌 참격이 터지는 순간 서로를 향해 질주해 엇갈려 벤다.
등장과 처치 연출은 state 'cutscene'에서 scene으로 나눠 진행한다. 그동안 hidden이라 플레이어가 몸통에 밀리지 않는다.
"""
import math
import random

from pico2d import SDL_KEYDOWN, SDLK_SPACE, SDLK_j, draw_circle, draw_line, draw_rectangle

import config
import dialogues
import game_world
import sound
from boss import AttackBox, Boss, StrikeWarning, spill_blood
from player import FLY_KEYS, MOVE_KEYS, Flash, Layer
from skills import WaveTrail
from sprite import Effect, Strip, get_image
from ui import DIALOGUE_BAR_H, Line, draw_overlay, draw_text, is_select

FRAME_W = 256
# 그림은 1배로 그린다. 발은 칸 아래에서 8칸 위, 발 가운데는 칸 가운데에서 등 쪽(오른쪽)으로 4칸이다.
CENTER_Y = 120
FEET_DX = 4
SPRITES = ('idle', 'sit', 'stand', 'slash', 'charge', 'release', 'dash', 'pass', 'guard', 'slam', 'hurt', 'death')
# 되풀이하는 동작의 초당 프레임. 나머지는 정한 시간 동안 한 번 재생하고 마지막 프레임에 멈춘다.
FPS = {'idle': 8, 'dash': 12, 'hurt': 6, 'sit': 1}
GHOST_OPACITY = 0.45
# 공격 전에 몸이 빛나는 정도. 검은 옷이라 다른 보스(BOSS_GLOW_OPACITY)만큼 빛나면 하얀 유령처럼 보인다.
GLOW_OPACITY = 0.25
STEP_GHOSTS = 7
# 발에서 몸 가운데까지의 높이. 잔상 섬광전에서 조준하는 자리다.
BODY_MID = 80
VIOLET = (196, 150, 255)
DEEP_VIOLET = (110, 60, 190)
GOLD = (255, 214, 90)
WHITE = (255, 250, 240)
# 배경음을 끄는 장면. 본모습이 드러날 때는 등장음만 들리고, 엇갈려 벤 뒤에는 칼 넣는 소리와 마지막 말만 들린다.
QUIET_SCENES = ('monologue', 'manifest', 'reveal', 'gaze', 'fade', 'fin_sheathe', 'fin_bleed', 'fin_words', 'fin_death',
                'fin_fade', 'fin_victory')
RED = (255, 80, 80)
BANNER_COLOR = (255, 92, 92)
BANNER_SUB_COLOR = (236, 206, 255)
BANNER_Y = 480
HINT_COLOR = (230, 220, 255)
# 칼을 내리꽂을 때 칼끝이 닿는 자리(몸 앞)와, 화로 불이 붙는 순간 커졌다가 돌아오는 배율
SLAM_TIP = 34
IGNITE_FLARE = 0.9
# 대사 3번째("보아라, 이 힘을!")에서 보랏빛 기운이 솟는다.
AURA_LINE = 2
WISP_COLORS = ((64, 30, 110), (40, 16, 70), (120, 70, 200), (8, 6, 11), (150, 100, 230))
MOTE_COLORS = ((255, 236, 160), (255, 214, 90), (255, 250, 230))
SPARK_COLORS = ((255, 250, 220), (255, 214, 90), (214, 160, 255))
# 잔상 섬광전: 칼이 맞부딪힐 때 두 몸이 칼끝 자리에서 떨어진 거리, 잔상이 달려 들어오는 거리
CLASH_GAP = 46
CLASH_RUSH = 240
CLASH_RUSH_TIME = 0.1
DUEL_SPARKS = 16
STREAK_LIFE = 0.13
RETICLE_R = 22


def lerp(a, b, t):
    return a + (b - a) * t


class Wisp:
    """그림자가 생겨날 때 옥좌로 빨려 드는 보랏빛 연기 조각."""

    def __init__(self, cx, cy):
        angle = random.uniform(0, 2 * math.pi)
        r = random.uniform(220, 420)
        self.x0, self.y0 = cx + math.cos(angle) * r, cy + math.sin(angle) * r * 0.6
        self.x1, self.y1 = cx + random.uniform(-30, 30), cy + random.uniform(-60, 50)
        self.life = random.uniform(0.6, 1.0)
        self.time = 0
        self.size = random.randint(6, 13)
        self.color = random.choice(WISP_COLORS)

    def update(self, dt):
        self.time += dt
        if self.time >= self.life:
            game_world.remove_object(self)

    def draw(self, camera):
        k = (self.time / self.life) ** 2
        x, y = lerp(self.x0, self.x1, k) - camera.x, lerp(self.y0, self.y1, k) - camera.y
        s = self.size * (1 - 0.6 * k) / 2
        draw_rectangle(x - s, y - s, x + s, y + s, *self.color, 255, True)


class Mote:
    """쓰러진 최종 보스에게서 빠져나와 플레이어에게 돌아가는 빛 조각. 위로 솟았다가 휘어 들어간다."""

    def __init__(self, x, y, player):
        self.player = player
        self.x0, self.y0 = x + random.uniform(-40, 40), y + random.uniform(10, 120)
        self.lift = random.uniform(140, 320)
        self.life = random.uniform(0.9, 1.4)
        self.time = 0
        self.size = random.randint(3, 7)
        self.color = random.choice(MOTE_COLORS)

    def update(self, dt):
        self.time += dt
        if self.time >= self.life:
            game_world.remove_object(self)

    def draw(self, camera):
        t = self.time / self.life
        x1, y1 = self.player.x, self.player.y + config.PLAYER_H / 2
        cx, cy = (self.x0 + x1) / 2, max(self.y0, y1) + self.lift
        x = (1 - t) ** 2 * self.x0 + 2 * (1 - t) * t * cx + t * t * x1 - camera.x
        y = (1 - t) ** 2 * self.y0 + 2 * (1 - t) * t * cy + t * t * y1 - camera.y
        s = self.size / 2
        draw_rectangle(x - s, y - s, x + s, y + s, *self.color, 255, True)


class Spark:
    """칼이 맞부딪힐 때 튀는 불똥."""

    def __init__(self, x, y):
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(260, 680)
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(angle) * speed, math.sin(angle) * speed
        self.life = self.total = random.uniform(0.18, 0.4)
        self.color = random.choice(SPARK_COLORS)

    def update(self, dt):
        self.life -= dt
        if self.life <= 0:
            game_world.remove_object(self)
            return
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy -= 900 * dt

    def draw(self, camera):
        k = 0.03 * self.life / self.total
        x, y = self.x - camera.x, self.y - camera.y
        for d in (0, 1):
            draw_line(x, y + d, x - self.vx * k, y + d - self.vy * k, *self.color)


class FinalWave:
    """최종 보스의 참격. 보랏빛 불길이 땅을 기어 화면 끝까지 간다. 뛰어넘어 피한다."""

    def __init__(self, x, direction, camera):
        self.x = x
        self.dir = direction
        self.camera = camera
        self.trail_left = config.WAVE_TRAIL_GAP
        self.effect = Effect('final-wave', x, config.GROUND_TOP, scale=config.FINAL_WAVE_SCALE, flip=direction < 0, loop=True)

    def update(self, dt):
        step = config.FINAL_WAVE_SPEED * dt
        self.x += self.dir * step
        self.effect.x = self.x
        self.effect.update(dt)
        self.trail_left -= step
        if self.trail_left <= 0:
            self.trail_left = config.WAVE_TRAIL_GAP
            game_world.add_object(WaveTrail('final-wave', self.x, config.GROUND_TOP, self.dir, 0.3), game_world.LAYER_EFFECT)
        left = self.camera.base_x - config.FINAL_WAVE_W
        if not left <= self.x <= left + config.SCREEN_W + 2 * config.FINAL_WAVE_W:
            game_world.remove_object(self)

    def draw(self, camera):
        self.effect.draw(camera)

    def get_bb(self):
        back = self.x - self.dir * config.FINAL_WAVE_W
        return min(back, self.x), config.GROUND_TOP, max(back, self.x), config.GROUND_TOP + config.FINAL_WAVE_H

    def handle_collision(self, group, other):
        pass


class FinaleBeam:
    """처치 연출에서 두 검사가 서로에게 날리는 참격. (x, y)에서 to_x까지 FINAL_FIN_WAVE_TIME 동안 간다."""

    def __init__(self, fx_name, x, to_x):
        self.from_x, self.to_x = x, to_x
        self.fx_name = fx_name
        self.dir = 1 if to_x > x else -1
        self.effect = Effect(fx_name, x, config.GROUND_TOP, scale=config.WAVE_FIRE_SCALE * 1.3, flip=self.dir < 0, loop=True)
        self.time = 0
        self.trail_left = 0

    def update(self, dt):
        self.time += dt
        x = lerp(self.from_x, self.to_x, min(1, self.time / config.FINAL_FIN_WAVE_TIME))
        self.trail_left -= abs(x - self.effect.x)
        self.effect.x = x
        self.effect.update(dt)
        if self.trail_left <= 0:
            self.trail_left = config.WAVE_TRAIL_GAP
            game_world.add_object(WaveTrail(self.fx_name, x, config.GROUND_TOP, self.dir, 0.45), game_world.LAYER_EFFECT)

    def draw(self, camera):
        self.effect.draw(camera)


class FlashDuel:
    """잔상 섬광전. 두 검사가 잔상만 남기고 사라지면, 보스가 나타날 자리에 잔상이 비친다.
    W A S D로 조준선을 옮기고(SPACE를 누르는 동안 빨라진다) 제한 시간 안에 J를 누르면 그 자리에서 칼이 맞부딪혀 불꽃이 튄다.
    시간 안에 맞받아치지 못하면 보스에게 베여 하트를 하나 잃는다. 회차가 지날수록 제한 시간이 줄고 잔상이 멀리 나타난다.
    조준선과 잔상은 화면 좌표다(보스방에서는 카메라가 멈춰 있다)."""

    def __init__(self, boss, rounds, first):
        self.boss = boss
        self.player = boss.player
        self.camera = boss.player.camera
        self.rounds = rounds
        self.first = first
        self.round = 0
        self.misses = 0
        self.cursor = [config.SCREEN_W / 2, config.SCREEN_H / 2]
        self.boost = False
        self.stun = 0
        self.target = None
        self.limit = 1
        self.side = 1
        self.streaks = []
        self.streak_timer = 0
        self.dim = 0
        self.phase = None
        self.timer = 0
        self.time = 0
        for x, y in ((boss.x, boss.y), (self.player.x, self.player.y)):
            game_world.add_object(Effect('blink-out', x, y, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)
        sound.play('blink')
        self.start('enter', config.FINAL_DUEL_ENTER)

    def start(self, phase, time):
        self.phase = phase
        self.timer = time
        self.time = 0

    def hides_player(self):
        return self.phase != 'exit'

    def handle_event(self, event):
        if event.key == SDLK_SPACE:
            self.boost = event.type == SDL_KEYDOWN
        elif event.type == SDL_KEYDOWN and event.key == SDLK_j:
            self.strike()

    def world(self, x, y):
        return x + self.camera.x, y + self.camera.y

    def update(self, dt):
        self.time += dt
        self.timer -= dt
        self.stun = max(0, self.stun - dt)
        self.update_streaks(dt)
        if self.phase == 'enter':
            self.dim = config.FINAL_DUEL_DIM * min(1, self.time / (config.FINAL_DUEL_ENTER / 2))
        elif self.phase == 'exit':
            self.dim = config.FINAL_DUEL_DIM * max(0, self.timer / config.FINAL_DUEL_EXIT)
        if self.phase == 'aim':
            self.move_cursor(dt)
            if self.timer <= 0:
                self.miss()
        elif self.timer <= 0:
            if self.phase == 'exit':
                self.boss.end_duel(self.misses == 0)
            else:
                self.next_round()

    def update_streaks(self, dt):
        """보이지 않는 두 검사가 부딪히며 스치는 빛줄기. 들어갈 때는 곳곳에서 불꽃도 튄다."""
        self.streaks = [(x, y, length, angle, color, age + dt) for x, y, length, angle, color, age in self.streaks if age + dt < STREAK_LIFE]
        if self.phase == 'exit':
            return
        self.streak_timer -= dt
        while self.streak_timer <= 0:
            self.streak_timer += config.FINAL_DUEL_STREAK_GAP
            x, y = random.uniform(0, config.SCREEN_W), random.uniform(140, config.SCREEN_H - 120)
            self.streaks.append((x, y, random.uniform(180, 520), random.uniform(-0.35, 0.35), random.choice((VIOLET, GOLD)), 0))
            if self.phase == 'enter' and random.random() < 0.35:
                wx, wy = self.world(x, y)
                game_world.add_object(Effect('hit-spark', wx, wy, speed=2), game_world.LAYER_EFFECT)
                self.camera.shake(0.08, 4)
                sound.play('streak', x)

    def move_cursor(self, dt):
        if self.stun > 0:
            return
        dx = self.player.held_axis(MOVE_KEYS)
        dy = self.player.held_axis(FLY_KEYS)
        if not (dx or dy):
            return
        speed = (config.FINAL_CURSOR_BOOST if self.boost else config.FINAL_CURSOR_SPEED) / math.hypot(dx, dy)
        self.cursor[0] = max(0, min(config.SCREEN_W, self.cursor[0] + dx * speed * dt))
        self.cursor[1] = max(0, min(config.SCREEN_H, self.cursor[1] + dy * speed * dt))

    def pick_target(self, near, far):
        """조준선에서 near~far 떨어진 영역 안의 자리. 그런 자리가 없으면 영역의 가장 먼 모서리 쪽으로 far까지만 간다."""
        left, bottom, right, top = config.FINAL_DUEL_AREA
        cx, cy = self.cursor
        for _ in range(40):
            angle = random.uniform(0, 2 * math.pi)
            d = random.uniform(near, far)
            x, y = cx + math.cos(angle) * d, cy + math.sin(angle) * d
            if left <= x <= right and bottom <= y <= top:
                return x, y
        corner_x = left if cx > (left + right) / 2 else right
        corner_y = bottom if cy > (bottom + top) / 2 else top
        d = math.hypot(corner_x - cx, corner_y - cy)
        k = min(1, far / d) if d else 1
        return max(left, min(right, cx + (corner_x - cx) * k)), max(bottom, min(top, cy + (corner_y - cy) * k))

    def next_round(self):
        if self.misses >= config.FINAL_DUEL_MAX_MISS or self.round >= len(self.rounds):
            self.finish()
            return
        limit, near, far = self.rounds[self.round]
        self.round += 1
        self.target = self.pick_target(near, far)
        self.limit = limit
        sound.play('streak', self.target[0], 0.6)
        self.start('aim', limit)

    def strike(self):
        if self.phase != 'aim' or self.stun > 0:
            return
        if math.hypot(self.cursor[0] - self.target[0], self.cursor[1] - self.target[1]) <= config.FINAL_DUEL_RADIUS:
            self.clash()
        else:
            self.stun = config.FINAL_DUEL_WHIFF
            self.camera.shake(0.1, 4)
            sound.play('swing')

    def clash(self):
        boss = self.boss
        self.side = random.choice((-1, 1))
        wx, wy = self.world(*self.target)
        game_world.add_object(Effect('parry', wx, wy - 40, scale=2, flip=self.side < 0), game_world.LAYER_EFFECT)
        game_world.add_object(Effect('hit-spark', wx, wy, speed=2, scale=2), game_world.LAYER_EFFECT)
        if self.round == len(self.rounds):
            game_world.add_object(Effect('crit-hit', wx, wy - 60, scale=2), game_world.LAYER_EFFECT)
        for _ in range(DUEL_SPARKS):
            game_world.add_object(Spark(wx, wy), game_world.LAYER_EFFECT)
        game_world.add_object(Flash(0.3, 0.1), game_world.LAYER_EFFECT)
        self.player.freeze(0.07)
        self.camera.shake(0.2, 10)
        sound.play('duel_clash', self.target[0])
        # 섬광전에서 맞받아쳐 깎는 피해로는 쓰러지지 않는다. 마지막 일격은 전투에서 낸다.
        boss.hp = max(1, boss.hp - boss.MAX_HP * config.FINAL_DUEL_HIT_DAMAGE)
        boss.flash = config.BOSS_FLASH_TIME
        self.start('clash', config.FINAL_DUEL_CLASH_TIME)

    def miss(self):
        self.misses += 1
        player = self.player
        wx, wy = self.world(*self.cursor)
        game_world.add_object(Effect('crit-hit', wx, wy - 60, scale=2), game_world.LAYER_EFFECT)
        spill_blood(wx, wy, 10, vy=160)
        game_world.add_object(Flash(0.35, 0.18), game_world.LAYER_EFFECT)
        player.freeze(0.1)
        self.camera.shake(0.35, 14)
        sound.play('hurt')
        if not player.god_mode:
            player.hp -= 1
        self.start('miss', config.FINAL_DUEL_MISS_TIME)

    def finish(self):
        """두 검사가 아레나 양쪽에 다시 나타난다."""
        boss, player = self.boss, self.player
        left = self.camera.base_x
        boss.x, boss.y, boss.facing = left + config.ABYSS_BOSS_SPAWN_X - 90, config.GROUND_TOP, -1
        player.x, player.y = left + config.ABYSS_BOSS_PLAYER_X + 180, config.GROUND_TOP
        player.prev_y, player.vy, player.facing = player.y, 0, 1
        player.change_state(player.run_state)
        for x, y in ((boss.x, boss.y), (player.x, player.y)):
            game_world.add_object(Effect('blink-in', x, y, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)
        sound.play('blink')
        self.start('exit', config.FINAL_DUEL_EXIT)

    def draw(self, camera):
        draw_overlay('assets/ui/black.png', self.dim)
        for x, y, length, angle, color, age in self.streaks:
            k = 1 - age / STREAK_LIFE
            dx, dy = math.cos(angle) * length * k / 2, math.sin(angle) * length * k / 2
            for d in (-1, 0, 1):
                draw_line(x - dx, y - dy + d, x + dx, y + dy + d, *color)
        if self.phase == 'aim':
            self.draw_target()
        elif self.phase == 'clash':
            self.draw_clash(camera)
        elif self.phase == 'miss':
            self.draw_miss(camera)
        if self.phase != 'exit':
            self.draw_reticle()
            self.draw_hint()

    def draw_target(self):
        tx, ty = self.target
        boss = self.boss
        flicker = 0.25 + 0.15 * math.sin(self.time * 40)
        wx, wy = self.world(tx, ty)
        facing = 1 if self.cursor[0] > tx else -1
        boss.draw_sprite('dash', 1, wx, wy - BODY_MID, facing, flicker)
        boss.draw_sprite('dash', 1, wx, wy - BODY_MID, facing, flicker * 0.8, flash=True)
        # 잔상을 감싼 네 모서리와 남은 시간 막대
        r = config.FINAL_DUEL_RADIUS + 6 + 4 * math.sin(self.time * 12)
        arm = 18
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = tx + sx * r, ty + sy * r
                draw_rectangle(min(x, x - sx * arm), y - 1.5, max(x, x - sx * arm), y + 1.5, *VIOLET, 255, True)
                draw_rectangle(x - 1.5, min(y, y - sy * arm), x + 1.5, max(y, y - sy * arm), *VIOLET, 255, True)
        remain = max(0, self.timer / self.limit)
        bar_w = 2 * r
        color = RED if remain < 0.35 else VIOLET
        draw_rectangle(tx - r, ty - r - 16, tx - r + bar_w * remain, ty - r - 10, *color, 255, True)

    def clash_points(self):
        """칼이 맞부딪히는 자리(월드)와, 그 양옆에 선 보스와 플레이어의 발."""
        wx, wy = self.world(*self.target)
        boss_x = wx + self.side * CLASH_GAP
        player_x = wx - self.side * CLASH_GAP
        return (boss_x, wy - BODY_MID), (player_x, wy - config.PLAYER_H / 2)

    def draw_clash(self, camera):
        (bx, by), (px, py) = self.clash_points()
        rush = max(0, 1 - self.time / CLASH_RUSH_TIME)
        # 맞부딪히기 직전까지 두 몸이 양옆에서 잔상을 남기며 달려 들어온다.
        for i in range(1, 4):
            d = CLASH_RUSH * rush * i / 3
            self.boss.draw_sprite('dash', 1, bx + self.side * d, by, -self.side, GHOST_OPACITY * (1 - i / 4))
            self.player.art.draw('dash', 0, px - self.side * d - camera.x, py - camera.y, GHOST_OPACITY * (1 - i / 4), self.side < 0)
        self.boss.draw_sprite('guard', 3, bx, by, -self.side)
        if self.boss.flash > 0:
            self.boss.draw_sprite('guard', 3, bx, by, -self.side, 0.6, flash=True)
        self.player.art.draw('cut', self.time, px - camera.x, py - camera.y, 1, self.side < 0, config.FINAL_DUEL_CLASH_TIME / 2)

    def draw_miss(self, camera):
        tx, ty = self.target
        cx, cy = self.cursor
        facing = 1 if cx > tx else -1
        # 보스가 잔상 자리에서 조준선을 지나 베고 지나간다.
        end_x, end_y = self.world(cx + facing * 90, cy)
        for d in (-2, -1, 0, 1, 2):
            draw_line(tx, ty + d, cx + facing * 90, cy + d, *VIOLET)
        self.boss.draw_sprite('pass', 8, end_x, end_y - BODY_MID, facing)
        wx, wy = self.world(cx, cy)
        self.player.art.draw('hit', self.time, wx - camera.x, wy - config.PLAYER_H / 2 - camera.y, 1, facing > 0)

    def draw_reticle(self):
        x, y = self.cursor
        if self.stun > 0:
            color = RED
        elif self.phase == 'aim' and math.hypot(x - self.target[0], y - self.target[1]) <= config.FINAL_DUEL_RADIUS:
            color = GOLD
        else:
            color = WHITE
        for r in (RETICLE_R, RETICLE_R + 1):
            draw_circle(x, y, r, *color)
        gap, arm = 8, 16 if not self.boost else 24
        for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            x0, y0 = x + sx * gap, y + sy * gap
            x1, y1 = x + sx * (gap + arm), y + sy * (gap + arm)
            draw_rectangle(min(x0, x1) - 1, min(y0, y1) - 1, max(x0, x1) + 1, max(y0, y1) + 1, *color, 255, True)

    def draw_hint(self):
        mid = config.SCREEN_W / 2
        title = f'잔상 섬광전  {self.round} / {len(self.rounds)}' if self.round else '잔상 섬광전'
        draw_text(24, mid, 96, title, GOLD, align=0.5, shadow=True)
        if self.first and self.round <= 1:
            draw_text(20, mid, 64, 'W A S D 조준 · SPACE 누르는 동안 가속 · J 맞받아치기', HINT_COLOR, align=0.5, shadow=True)


class FinalBoss(Boss):
    TELEGRAPH_STATES = ('slash_windup', 'wave_charge', 'iai_vanish')
    NAME = '빛을 삼킨 검사'
    MAX_HP = config.FINAL_HP
    W = config.FINAL_W
    H = config.FINAL_H
    CONTACT_DAMAGE = False

    def __init__(self, route, player, remains=()):
        throne_x, throne_y = route.boss_x + config.FINAL_THRONE[0], config.FINAL_THRONE[1]
        super().__init__(throne_x, throne_y, player, None)
        self.route = route
        self.remains = list(remains)
        self.throne = (throne_x, throne_y)
        self.spawn_x = route.boss_x + config.ABYSS_BOSS_SPAWN_X
        self.sprites = {name: Strip(f'assets/monster/final_{name}.png', FRAME_W, 1) for name in SPRITES}
        self.flash_sprites = {name: Strip(f'assets/monster/final_{name}_flash.png', FRAME_W, 1) for name in SPRITES}
        self.shadow = Strip('assets/monster/final_sit_shadow.png', FRAME_W, 1)
        self.anim, self.anim_frames, self.anim_time, self.anim_length = 'sit', (0,), 0, None
        # 잔상: (동작, 프레임, x, y, 보는 쪽, 지난 시간)
        self.ghosts = []
        self.aura = None
        self.rage_aura = None
        self.shield_fx = None
        self.rage = False
        self.pattern = 0
        self.combo = 0
        self.waves = 0
        self.step_from = self.step_to = (self.x, self.y)
        self.iai_from = self.iai_to = self.x
        self.duels = 0
        self.duel_pending = False
        self.duel = None
        self.kill_by_dash = False
        # 연출: 지금 장면과 장면 시간, 화면을 덮는 검정, 레터박스, 옥좌의 그림자와 본모습이 보이는 정도, 화로가 붙은 뒤 지난 시간
        self.scene = None
        self.scene_time = 0
        self.black = 0
        self.letter = 0
        self.shadow_opacity = 0
        self.body_opacity = 0
        self.ignited = None
        self.said = False
        self.slammed = False
        self.crossed = False
        self.blood_timer = 0
        self.wisp_timer = 0
        self.banner = ('', '')
        self.banner_timer = 0
        self.line = None
        self.line_index = 0
        self.beams = []
        # 배너와 대사는 HUD 위에 그린다.
        self.overlay = Layer(self.draw_front)
        game_world.add_object(self.overlay, game_world.LAYER_UI)
        player.enter_boss_fight(self)
        self.hidden = True
        self.enter('cutscene')
        self.start_scene('monologue')

    def music(self):
        if self.scene in QUIET_SCENES:
            return None
        return 'final' if self.route.final else 'final_intro'

    # ---- 그리기 도우미 ----
    def pose(self, name, frames=None, time=None):
        """name 동작을 처음부터 그린다. frames는 쓸 프레임 번호이고, time이면 그 시간 동안 한 번 재생하고 마지막 프레임에 멈춘다."""
        self.anim = name
        self.anim_frames = frames or tuple(range(self.sprites[name].count))
        self.anim_time = 0
        self.anim_length = time

    def frame(self):
        frames = self.anim_frames
        if self.anim_length:
            return frames[min(int(self.anim_time / self.anim_length * len(frames)), len(frames) - 1)]
        return frames[int(self.anim_time * FPS.get(self.anim, 10)) % len(frames)]

    def draw_sprite(self, name, frame, x, y, facing, opacity=1, flash=False, camera=None):
        """발이 월드 (x, y)에 닿게 그린다. camera가 없으면 플레이어 카메라를 쓴다."""
        camera = camera or self.player.camera
        sprite = (self.flash_sprites if flash else self.sprites)[name]
        sprite.draw(frame, x + FEET_DX * facing - camera.x, y + CENTER_Y - camera.y, opacity, flip=facing > 0)

    def add_ghost(self):
        self.ghosts.append((self.anim, self.frame(), self.x, self.y, self.facing, 0))

    def step(self, x, y):
        """지나온 길에 잔상을 남기며 (x, y)로 단숨에 옮겨 간다."""
        for i in range(STEP_GHOSTS):
            t = i / STEP_GHOSTS
            self.ghosts.append((self.anim, self.frame(), lerp(self.x, x, t), lerp(self.y, y, t), self.facing, 0))
        self.x, self.y = x, y

    def show_banner(self, title, sub, time):
        self.banner = (title, sub)
        self.banner_timer = time

    def clamp_x(self, x):
        left = self.player.camera.base_x + self.W / 2 + 24
        right = self.arena_right() - self.W / 2 - 24
        return max(left, min(right, x))

    # ---- 상태 ----
    def holds_player(self):
        return self.state in ('cutscene', 'duel')

    def hides_player(self):
        return self.duel is not None and self.duel.hides_player()

    def letterbox(self):
        if self.state == 'intro':
            return max(0, 1 - self.time / config.BOSS_INTRO_TIME)
        return self.letter if self.state == 'cutscene' else 0

    def time_rate(self):
        if self.rage and self.state not in ('recover', 'groggy', 'duel', 'intro'):
            return config.FINAL_RAGE_SPEED
        return 1

    def damage_rate(self):
        if self.state == 'groggy':
            return config.FINAL_GROGGY_DAMAGE_RATE
        if self.state == 'recover':
            return 1
        return config.FINAL_ARMOR_RATE

    def take_hit(self, damage, by_dash=False):
        if self.hidden or self.state in ('cutscene', 'intro', 'duel'):
            return
        if self.state == 'shield':
            self.block_slash(self.x, self.y + self.H * 0.6)
            return
        super().take_hit(damage, by_dash)

    def lose_hp(self, amount):
        if self.hidden or self.state in ('cutscene', 'intro', 'duel', 'shield'):
            return
        super().lose_hp(amount)

    def on_damaged(self):
        ratio = self.hp / self.MAX_HP
        if not self.rage and ratio <= config.FINAL_RAGE_RATIO:
            self.rage = True
            self.rage_aura = Effect('final-aura', 0, 0, self, scale=1.05, loop=True)
            self.rage_aura.opacity = 0.55
            self.player.camera.shake(0.4, 10)
            sound.play('rage')
            self.show_banner('빛을 삼킨 검', '빼앗은 빛이 폭주한다!', 1.8)
        if self.duels < len(config.FINAL_DUEL_HP) and ratio <= config.FINAL_DUEL_HP[self.duels]:
            self.duel_pending = True

    def handle_event(self, event):
        if self.duel:
            self.duel.handle_event(event)
        elif self.line and is_select(event):
            self.line.confirm()

    def update(self, dt):
        self.ghosts = [(*g[:5], g[5] + dt) for g in self.ghosts if g[5] + dt < config.FINAL_GHOST_TIME]
        self.banner_timer = max(0, self.banner_timer - dt)
        for effect in (self.aura, self.rage_aura, self.shield_fx):
            if effect:
                effect.update(dt)
        if self.state == 'cutscene':
            self.time += dt
            self.flash = max(0, self.flash - dt)
            self.anim_time += dt
            self.update_scene(dt)
            return
        super().update(dt)

    def think(self, dt):
        self.anim_time += dt
        if self.duel:
            self.duel.update(dt)
            return
        self.timer -= dt
        if self.state == 'slash_step':
            k = 1 - max(0, self.timer) / config.FINAL_STEP_DASH
            self.add_ghost()
            self.x = lerp(self.step_from[0], self.step_to[0], k)
        if self.timer <= 0:
            self.next_state()

    def next_state(self):
        s = self.state
        if s in ('intro', 'recover', 'groggy'):
            if s == 'intro':
                self.aura = None
            self.face_player()
            self.pose('idle')
            self.enter('idle', config.FINAL_IDLE_TIME)
        elif s == 'idle':
            if self.duel_pending:
                self.start_duel()
                return
            kind = config.FINAL_PATTERN[self.pattern % len(config.FINAL_PATTERN)]
            self.pattern += 1
            getattr(self, f'start_{kind}')()
        elif s == 'slash_step':
            self.windup_slash()
        elif s == 'slash_windup':
            self.strike_slash()
        elif s == 'slash_strike':
            self.pose('slash', (3,) if self.combo == 1 else (7, 8), config.FINAL_SLASH_FOLLOW)
            self.enter('slash_follow', config.FINAL_SLASH_FOLLOW)
        elif s == 'slash_follow':
            if self.combo < config.FINAL_SLASH_COUNT:
                self.windup_slash()
            else:
                self.enter('recover', config.FINAL_RECOVER_TIME)
        elif s == 'wave_charge':
            self.release_wave()
        elif s == 'wave_release':
            if self.rage and self.waves < 2:
                self.charge_wave(config.FINAL_WAVE_GAP)
            else:
                self.enter('recover', config.FINAL_RECOVER_TIME)
        elif s == 'iai_vanish':
            self.mark_iai()
        elif s == 'iai_mark':
            self.cut_iai()
        elif s == 'iai_cut':
            self.enter('recover', config.FINAL_RECOVER_TIME)
        elif s == 'shield':
            self.shield_fx = None
            self.enter('recover', config.FINAL_RECOVER_TIME)

    # ---- 베기 연격: 플레이어 앞으로 잔상을 남기며 파고들어 두 번 벤다 ----
    def start_slash(self):
        self.combo = 0
        px = self.player.x
        side = 1 if self.x >= px else -1
        left = self.player.camera.base_x + self.W
        right = self.arena_right() - self.W
        if not left <= px + side * config.FINAL_SLASH_GAP <= right:
            side = -side
        self.step_from = (self.x, self.y)
        self.step_to = (self.clamp_x(px + side * config.FINAL_SLASH_GAP), self.y)
        self.facing = 1 if self.step_to[0] > self.x else -1
        self.pose('dash')
        self.enter('slash_step', config.FINAL_STEP_DASH)

    def windup_slash(self):
        self.face_player()
        first = self.combo == 0
        self.pose('slash', (1,) if first else (4, 5), config.FINAL_SLASH_WINDUP)
        left, right = self.front_span(config.FINAL_SLASH_REACH)
        self.add_hazard(StrikeWarning(left, config.GROUND_TOP, right, config.GROUND_TOP + config.FINAL_SLASH_H,
                                      config.FINAL_SLASH_WINDUP / self.time_rate()))
        self.enter('slash_windup', config.FINAL_SLASH_WINDUP)

    def strike_slash(self):
        self.combo += 1
        self.pose('slash', (2, 3) if self.combo == 1 else (6, 7), config.FINAL_SLASH_STRIKE)
        left, right = self.front_span(config.FINAL_SLASH_REACH)
        self.add_attack(AttackBox(left, config.GROUND_TOP, right, config.GROUND_TOP + config.FINAL_SLASH_H, config.FINAL_SLASH_STRIKE))
        self.player.camera.shake(0.12, 5)
        sound.play('heavy_swing')
        self.enter('slash_strike', config.FINAL_SLASH_STRIKE)

    # ---- 참격: 기를 모아 보랏빛 불길을 날린다. 폭주하면 두 번 ----
    def start_wave(self):
        self.waves = 0
        self.charge_wave(config.FINAL_WAVE_CHARGE)

    def charge_wave(self, time):
        self.face_player()
        self.pose('charge', None, time)
        self.aura = Effect('final-aura', 0, 0, self, scale=1.0, loop=True)
        sound.play('wave_level_1')
        self.enter('wave_charge', time)

    def release_wave(self):
        self.waves += 1
        self.aura = None
        self.pose('release', None, config.FINAL_WAVE_RELEASE)
        x = self.x + self.facing * (self.W / 2 + config.WAVE_START_GAP)
        self.add_attack(FinalWave(x, self.facing, self.player.camera))
        self.player.camera.shake(0.2, 8)
        sound.play('wave_release_3' if self.rage else 'wave_release_2')
        self.enter('wave_release', config.FINAL_WAVE_RELEASE)

    # ---- 초속발도: 사라졌다가 플레이어를 사이에 두고 반대쪽까지 낮게 베고 지나간다. 뛰어 피한다 ----
    def start_iai(self):
        sound.play('iai_draw')
        self.face_player()
        self.pose('dash')
        self.enter('iai_vanish', config.FINAL_IAI_VANISH)

    def mark_iai(self):
        self.add_ghost()
        self.hidden = True
        px = self.player.x
        side = 1 if self.x >= px else -1
        self.iai_from = self.clamp_x(px + side * config.FINAL_IAI_HALF_W)
        self.iai_to = self.clamp_x(px - side * config.FINAL_IAI_HALF_W)
        left, right = sorted((self.iai_from, self.iai_to))
        self.add_hazard(StrikeWarning(left, config.GROUND_TOP, right, config.GROUND_TOP + config.FINAL_IAI_H,
                                      config.FINAL_IAI_MARK / self.time_rate()))
        self.enter('iai_mark', config.FINAL_IAI_MARK)

    def cut_iai(self):
        self.hidden = False
        self.x = self.iai_from
        self.facing = 1 if self.iai_to > self.iai_from else -1
        self.pose('pass', None, config.FINAL_IAI_CUT)
        self.step(self.iai_to, self.y)
        left, right = sorted((self.iai_from, self.iai_to))
        self.add_attack(AttackBox(left, config.GROUND_TOP, right, config.GROUND_TOP + config.FINAL_IAI_H, config.FINAL_SLASH_STRIKE))
        game_world.add_object(Effect('skill-iai-cut', (left + right) / 2, config.GROUND_TOP + config.FINAL_IAI_H / 2,
                                     scale=config.IAI_CUT_SCALE, flip=self.facing < 0), game_world.LAYER_EFFECT)
        self.player.camera.shake(*config.IAI_CLICK_SHAKE)
        sound.play('iai_slice')
        self.enter('iai_cut', config.FINAL_IAI_CUT)

    # ---- 방어막: 켜져 있는 동안 모든 공격을 튕겨 낸다 ----
    def start_shield(self):
        self.face_player()
        self.pose('guard', None, 0.35)
        self.shield_fx = Effect('final-shield', 0, 0, self, scale=config.FINAL_SHIELD_SCALE, loop=True)
        sound.play('shield_on')
        self.enter('shield', config.FINAL_SHIELD_TIME)

    # ---- 잔상 섬광전 ----
    def start_duel(self):
        self.duel_pending = False
        for attack in self.attacks:
            game_world.remove_object(attack)
        self.attacks.clear()
        self.aura = self.shield_fx = None
        self.player.cancel_wave_charge()
        self.hidden = True
        self.duel = FlashDuel(self, config.FINAL_DUEL_ROUNDS[self.duels], self.duels == 0)
        self.enter('duel')

    def end_duel(self, success):
        self.duel = None
        self.hidden = False
        self.duels += 1
        self.duel_pending = self.duels < len(config.FINAL_DUEL_HP) and self.hp <= self.MAX_HP * config.FINAL_DUEL_HP[self.duels]
        self.face_player()
        if success:
            self.show_banner('섬광전 승리!', '빈틈이 크게 열렸다!', 1.4)
            sound.play('kill_perfect')
            self.pose('hurt')
            self.enter('groggy', config.FINAL_GROGGY_TIME)
        else:
            self.pose('idle')
            self.enter('recover', config.FINAL_RECOVER_TIME)

    # ---- 등장 연출 ----
    def start_scene(self, scene):
        self.scene = scene
        self.scene_time = 0
        player = self.player
        if scene == 'manifest':
            player.line = dialogues.FINAL_SENSE_LINE
            player.play_execution('idle', player.x, player.y, 1 if self.x > player.x else -1)
        elif scene == 'reveal':
            game_world.add_object(Flash(0.55, 0.5), game_world.LAYER_EFFECT)
            game_world.add_object(Effect('implosion', self.x, self.y + 90, scale=1.6), game_world.LAYER_EFFECT)
            player.camera.shake(0.3, 8)
            sound.play('final_reveal')
        elif scene == 'still':
            for remain in self.remains:
                game_world.remove_object(remain)
            player.x, player.y = self.route.boss_x + config.ABYSS_BOSS_PLAYER_X, config.GROUND_TOP
            player.play_execution('idle', player.x, player.y, 1)
        elif scene == 'stand':
            self.pose('stand', None, config.FINAL_STAND_TIME)
        elif scene == 'step':
            self.pose('dash')
            self.facing = 1
            self.step_from = (self.x, self.y)
        elif scene == 'land':
            self.x, self.y = self.spawn_x, config.GROUND_TOP
            self.facing = -1
            self.pose('idle')
            game_world.add_object(Effect('heavy-landing', self.x, self.y), game_world.LAYER_EFFECT)
            player.camera.shake(0.15, 5)
            sound.play('land_heavy')
        elif scene == 'slam':
            self.pose('slam', None, config.FINAL_SLAM_TIME)
        elif scene == 'dialogue':
            self.pose('idle')
            self.line_index = 0
            self.line = Line(dialogues.FINAL_DIALOGUES[0])
        elif scene.startswith('fin_'):
            self.start_finale_scene(scene)

    def update_scene(self, dt):
        t = self.scene_time = self.scene_time + dt
        scene = self.scene
        route = self.route
        if self.ignited is not None:
            self.ignited += dt
            k = min(1, self.ignited / config.FINAL_IGNITE_TIME)
            route.domain = k
            route.flame_opacity = 1
            route.flame_scale = 1 + IGNITE_FLARE * (1 - k)
        if scene == 'monologue':
            if not self.said and t >= config.FINAL_MONOLOGUE_DELAY:
                self.said = True
                self.player.line = dialogues.FINAL_MONOLOGUE
            if t >= config.FINAL_MONOLOGUE_DELAY + config.FINAL_MONOLOGUE_TIME:
                self.start_scene('manifest')
        elif scene == 'manifest':
            k = min(1, t / config.FINAL_MANIFEST_TIME)
            route.flame_opacity = 1 - (1 - config.FINAL_DIM_FLAMES) * k
            route.flame_scale = 1 - (1 - config.FINAL_DIM_FLAME_SCALE) * k
            self.shadow_opacity = k * k
            self.wisp_timer -= dt
            while self.wisp_timer <= 0:
                self.wisp_timer += 1 / config.FINAL_SMOKE_RATE
                game_world.add_object(Wisp(self.x, self.y + 90), game_world.LAYER_EFFECT)
            self.player.camera.shake(0.1, 1 + 4 * k)
            if t >= config.FINAL_MANIFEST_TIME:
                self.start_scene('reveal')
        elif scene == 'reveal':
            k = min(1, t / config.FINAL_REVEAL_TIME)
            self.body_opacity = k
            self.shadow_opacity = 1 - k
            if t >= config.FINAL_REVEAL_TIME:
                self.start_scene('gaze')
        elif scene == 'gaze':
            if t >= config.FINAL_GAZE_TIME:
                self.start_scene('fade')
        elif scene == 'fade':
            self.black = min(1, t / config.FINAL_FADE_TIME)
            if t >= config.FINAL_FADE_TIME:
                self.start_scene('still')
        elif scene == 'still':
            self.black = max(0, 1 - t / config.FINAL_FADE_TIME)
            self.letter = min(1, t / config.FINAL_STILL_TIME)
            if t >= config.FINAL_STILL_TIME:
                self.start_scene('stand')
        elif scene == 'stand':
            if t >= config.FINAL_STAND_TIME:
                self.start_scene('step')
        elif scene == 'step':
            k = min(1, t / config.FINAL_STEP_TIME)
            ease = 1 - (1 - k) ** 2
            self.add_ghost()
            self.x = lerp(self.step_from[0], self.spawn_x, ease)
            self.y = lerp(self.step_from[1], config.GROUND_TOP, ease) + math.sin(k * math.pi) * 40
            if t >= config.FINAL_STEP_TIME:
                self.start_scene('land')
        elif scene == 'land':
            if t >= config.FINAL_LAND_TIME:
                self.start_scene('slam')
        elif scene == 'slam':
            if not self.slammed and t >= config.FINAL_SLAM_HIT:
                self.slammed = True
                self.ignite()
            if t >= config.FINAL_SLAM_TIME:
                self.start_scene('dialogue')
        elif scene == 'dialogue':
            self.line.update(dt)
            if self.line.done:
                self.line_index += 1
                if self.line_index < len(dialogues.FINAL_DIALOGUES):
                    self.line = Line(dialogues.FINAL_DIALOGUES[self.line_index])
                    if self.line_index == AURA_LINE:
                        self.aura = Effect('final-aura', 0, 0, self, scale=1.15, loop=True)
                        self.player.camera.shake(0.5, 10)
                        sound.play('rage')
                        game_world.add_object(Effect('implosion', self.x, self.y + 80, scale=1.4), game_world.LAYER_EFFECT)
                else:
                    self.start_fight()
        else:
            self.update_finale(dt)

    def ignite(self):
        """칼이 바닥에 꽂히는 순간: 화면이 흔들리고, 양옆 화로가 붉게 붙고, 배경이 결전장으로 바뀌며 배너가 뜬다."""
        player = self.player
        player.camera.shake(*config.FINAL_IGNITE_SHAKE)
        sound.play('final_ignite')
        player.freeze(0.08)
        game_world.add_object(Effect('exec-ground-slam', self.x + self.facing * SLAM_TIP, config.GROUND_TOP, speed=1.4, scale=1.8),
                              game_world.LAYER_EFFECT)
        game_world.add_object(Flash(*config.FINAL_IGNITE_FLASH), game_world.LAYER_EFFECT)
        self.ignited = 0
        self.route.final = True
        self.show_banner('최후의 결전', self.NAME, config.FINAL_BANNER_TIME)

    def start_fight(self):
        self.scene = None
        self.line = None
        self.hidden = False
        self.letter = 1
        self.player.end_execution()
        self.enter('intro', config.BOSS_INTRO_TIME)

    def skip_intro(self):
        """개발자 테스트: 등장 연출을 건너뛰고 결전장에서 싸울 자리로 간다."""
        route, player = self.route, self.player
        route.domain, route.final, route.flame_opacity, route.flame_scale = 1, True, 1, 1
        self.x, self.y, self.facing = self.spawn_x, config.GROUND_TOP, -1
        self.body_opacity = 1
        self.pose('idle')
        player.x, player.y = route.boss_x + config.ABYSS_BOSS_PLAYER_X, config.GROUND_TOP
        player.facing = 1
        self.start_fight()

    # ---- 처치 연출 ----
    def fall(self, by_dash):
        self.kill_by_dash = by_dash
        player = self.player
        self.duel = None
        self.aura = self.rage_aura = self.shield_fx = None
        self.hidden = True
        self.body_opacity = 1
        player.cancel_wave_charge()
        player.freeze(config.BOSS_DEATH_HIT_STOP)
        player.camera.shake(config.BOSS_DEATH_SHAKE_TIME, config.BOSS_DEATH_SHAKE_AMP)
        self.enter('cutscene')
        self.start_scene('fin_part')

    def edge(self, offset):
        return self.route.boss_x + offset

    def start_finale_scene(self, scene):
        player = self.player
        y = config.GROUND_TOP
        if scene == 'fin_part':
            # 두 검사가 화면 양 끝으로 물러나 마주 선다.
            self.pose('idle')
            self.facing = -1
            self.step(self.edge(config.FINAL_FIN_RIGHT), y)
            player.play_execution('idle', self.edge(config.FINAL_FIN_LEFT), y, 1)
        elif scene == 'fin_charge':
            player.play_execution('wave_charge', player.x, y, 1)
            player.wave_aura = Effect('wave-aura-s3', 0, 0, player, loop=True)
            player.wave_sparks = Effect('wave-sparks-s3', 0, 0, player, loop=True)
            self.pose('charge', None, config.FINAL_FIN_CHARGE_TIME * 0.6)
            self.aura = Effect('final-aura', 0, 0, self, loop=True)
            sound.play('wave_charge', loops=-1)
        elif scene == 'fin_release':
            player.cancel_wave_charge()
            self.aura = None
            player.play_execution('wave_release', player.x, y, 1, config.FINAL_FIN_RELEASE_TIME)
            self.pose('release', None, config.FINAL_FIN_RELEASE_TIME)
            mid = (player.x + self.x) / 2
            self.beams = [FinaleBeam('wave-fire-s3-l3', player.x + config.WAVE_START_GAP, mid),
                          FinaleBeam('final-wave', self.x - config.WAVE_START_GAP, mid)]
            for beam in self.beams:
                game_world.add_object(beam, game_world.LAYER_EFFECT)
            player.camera.shake(0.3, 10)
            sound.play('wave_release_3')
        elif scene == 'fin_rush':
            self.burst_beams()
            self.crossed = False
            self.step_from = (player.x, self.x)
            sound.play('dash')
            player.play_execution('dash', player.x, y, 1)
            self.pose('dash')
        elif scene == 'fin_hold':
            player.play_execution('cut', self.edge(config.FINAL_FIN_PLAYER_END), y, 1, 0.25)
            self.pose('pass', (5, 6, 7, 8), 0.25)
        elif scene == 'fin_sheathe':
            player.play_execution('sheathe', player.x, y, 1, config.IAI_SHEATHE_TIME)
        elif scene == 'fin_bleed':
            self.bleed()
        elif scene == 'fin_words':
            self.line = Line(dialogues.FINAL_LAST_WORDS)
        elif scene == 'fin_death':
            self.line = None
            self.pose('death', None, config.FINAL_FIN_DEATH_TIME)
        elif scene == 'fin_victory':
            sound.play('relic')
            game_world.add_object(Effect('holy-pillar', player.x, player.y, speed=1.2), game_world.LAYER_EFFECT)
            game_world.add_object(Flash(0.5, 0.5), game_world.LAYER_EFFECT)
            self.line = Line(dialogues.FINAL_VICTORY_LINE)

    def update_finale(self, dt):
        t = self.scene_time
        scene = self.scene
        player = self.player
        if scene == 'fin_part':
            self.letter = min(1, t / config.FINAL_FIN_PART_TIME)
            if t >= config.FINAL_FIN_PART_TIME:
                self.start_scene('fin_charge')
        elif scene == 'fin_charge':
            k = min(1, t / config.FINAL_FIN_CHARGE_TIME)
            enter = player.art.sprites['wave_charge'].count / player.art.fps['wave_charge']
            if player.execute_state.ANIMATION == 'wave_charge' and t >= enter:
                player.play_execution('wave_hold', player.x, player.y, 1)
            for effect in (player.wave_aura, player.wave_sparks):
                effect.update(dt)
                effect.scale = 0.6 + 0.6 * k
            self.aura.scale = 0.8 + 0.8 * k
            player.camera.shake(0.1, 2 + 6 * k)
            if t >= config.FINAL_FIN_CHARGE_TIME:
                self.start_scene('fin_release')
        elif scene == 'fin_release':
            if t >= config.FINAL_FIN_WAVE_TIME:
                self.start_scene('fin_rush')
        elif scene == 'fin_rush':
            k = min(1, t / config.FINAL_FIN_RUSH_TIME)
            ease = k * k * (3 - 2 * k)
            self.add_ghost()
            player.trail.append((player.x, player.y, 0))
            player.x = lerp(self.step_from[0], self.edge(config.FINAL_FIN_PLAYER_END), ease)
            self.x = lerp(self.step_from[1], self.edge(config.FINAL_FIN_BOSS_END), ease)
            if not self.crossed and player.x >= self.x:
                self.crossed = True
                self.cross()
            if t >= config.FINAL_FIN_RUSH_TIME:
                self.start_scene('fin_hold')
        elif scene == 'fin_hold':
            if t >= config.FINAL_FIN_HOLD_TIME:
                self.start_scene('fin_sheathe')
        elif scene == 'fin_sheathe':
            if t - dt < config.IAI_SHEATHE_TIME - config.IAI_SHEATHE_SOUND_LEAD <= t:
                sound.play('iai_sheathe')
            if t >= config.IAI_SHEATHE_TIME:
                self.start_scene('fin_bleed')
        elif scene in ('fin_bleed', 'fin_words'):
            self.blood_timer -= dt
            if self.blood_timer <= 0:
                self.blood_timer = 0.12
                spill_blood(self.x, self.y + 70, 2, vy=60)
            if scene == 'fin_bleed' and t >= config.FINAL_FIN_BLEED_TIME:
                self.start_scene('fin_words')
            elif scene == 'fin_words' and self.line_finished(dt):
                self.start_scene('fin_death')
        elif scene == 'fin_death':
            if t >= config.FINAL_FIN_DEATH_TIME:
                game_world.add_object(Effect('heavy-landing', self.x, self.y), game_world.LAYER_EFFECT)
                player.camera.shake(0.2, 6)
                sound.play('land_heavy')
                self.start_scene('fin_fade')
        elif scene == 'fin_fade':
            k = min(1, t / config.FINAL_FIN_FADE_TIME)
            self.body_opacity = 1 - k
            self.wisp_timer -= dt
            while self.wisp_timer <= 0:
                self.wisp_timer += 1 / config.FINAL_FIN_MOTE_RATE
                game_world.add_object(Mote(self.x, self.y, player), game_world.LAYER_EFFECT)
            if t >= config.FINAL_FIN_FADE_TIME:
                self.start_scene('fin_victory')
        elif scene == 'fin_victory':
            if self.line_finished(dt):
                self.finish()

    def line_finished(self, dt):
        """대사를 넘겼거나, 다 나온 뒤 FINAL_FIN_LINE_TIME이 지났으면 참이다."""
        self.line.update(dt)
        return self.line.done or (self.line.shown >= self.line.length and self.scene_time >= config.FINAL_FIN_LINE_TIME)

    def burst_beams(self):
        """가운데에서 부딪힌 두 참격이 터진다."""
        player = self.player
        x = self.beams[0].to_x
        for beam in self.beams:
            game_world.remove_object(beam)
        self.beams = []
        y = config.GROUND_TOP + 60
        game_world.add_object(Effect('plasma-explosion', x, y, scale=3.6), game_world.LAYER_EFFECT)
        game_world.add_object(Effect('abyss-explosion', x, y, scale=3), game_world.LAYER_EFFECT)
        game_world.add_object(Effect('impact-frame', player.camera.base_x + config.SCREEN_W / 2, player.camera.y + config.SCREEN_H / 2,
                                     speed=config.IMPACT_FRAME_SPEED, scale=config.IMPACT_FRAME_SCALE), game_world.LAYER_EFFECT)
        game_world.add_object(Flash(*config.FINAL_FIN_BURST_FLASH), game_world.LAYER_EFFECT)
        player.camera.shake(*config.FINAL_FIN_BURST_SHAKE)
        player.freeze(0.12)
        sound.play('explosion')
        sound.play('cut_boom')

    def cross(self):
        """질주하던 두 검사가 엇갈리는 순간. 시간이 느려진다."""
        player = self.player
        x = (player.x + self.x) / 2
        game_world.add_object(Effect('skill-iai-cut', x, config.GROUND_TOP + 80, scale=config.IAI_CUT_SCALE), game_world.LAYER_EFFECT)
        game_world.add_object(Effect('crit-hit', x, config.GROUND_TOP + 40, scale=2), game_world.LAYER_EFFECT)
        for _ in range(DUEL_SPARKS):
            game_world.add_object(Spark(x, config.GROUND_TOP + 80), game_world.LAYER_EFFECT)
        game_world.add_object(Flash(0.5, 0.15), game_world.LAYER_EFFECT)
        player.camera.shake(0.3, 12)
        player.slow_motion(*config.FINAL_FIN_CROSS_SLOW)
        sound.play('duel_clash')

    def bleed(self):
        """플레이어가 칼을 넣는 소리와 함께 보스의 몸에서 피가 터진다."""
        player = self.player
        player.freeze(config.IAI_CLICK_HIT_STOP)
        player.camera.shake(*config.IAI_CLICK_SHAKE)
        sound.play('iai_slice')
        game_world.add_object(Flash(*config.IAI_CLICK_FLASH), game_world.LAYER_EFFECT)
        cut_y = self.y + 80
        for dx in (-20, 0, 20):
            game_world.add_object(Effect('blood-spray', self.x + dx, cut_y, scale=2, flip=dx < 0), game_world.LAYER_EFFECT)
        spill_blood(self.x, cut_y, 22, vy=220)
        self.pose('hurt', None, 0.3)

    def finish(self):
        player = self.player
        player.gain_gold(self.gold(self.kill_by_dash, 0), self.x, self.y + self.H)
        player.kills += 1
        game_world.remove_object(self)
        game_world.remove_object(self.overlay)
        player.end_boss_fight()
        player.facing = 1
        self.clear_stage()

    # ---- 그리기 ----
    def draw_telegraphs(self, camera):
        if self.state == 'wave_charge':
            edge = camera.x + config.SCREEN_W if self.facing > 0 else camera.x
            left, right = sorted((self.x, edge))
            warn = get_image('assets/ui/warning.png')
            warn.opacify(0.3)
            warn.draw_to_origin(left - camera.x, config.GROUND_TOP - camera.y, right - left, config.FINAL_WAVE_H)
            warn.opacify(1)
        elif self.state == 'iai_mark':
            # 다시 나타날 자리에 희미한 잔상이 비친다.
            facing = 1 if self.iai_to > self.iai_from else -1
            glint = 0.3 + 0.2 * math.sin(self.time * 30)
            self.draw_sprite('pass', 0, self.iai_from, self.y, facing, glint, flash=True, camera=camera)

    def draw(self, camera):
        if self.duel:
            self.duel.draw(camera)
            return
        self.draw_telegraphs(camera)
        for name, frame, x, y, facing, age in self.ghosts:
            self.draw_sprite(name, frame, x, y, facing, GHOST_OPACITY * (1 - age / config.FINAL_GHOST_TIME), camera=camera)
        if self.state == 'cutscene':
            if self.shadow_opacity > 0:
                self.shadow.draw(0, self.x + FEET_DX * self.facing - camera.x, self.y + CENTER_Y - camera.y, self.shadow_opacity,
                                 flip=self.facing > 0)
            if self.body_opacity <= 0:
                return
        elif self.hidden:
            return
        if self.rage_aura:
            self.rage_aura.draw(camera)
        if self.aura:
            self.aura.draw(camera)
        frame = self.frame()
        self.draw_sprite(self.anim, frame, self.x, self.y, self.facing, self.body_opacity, camera=camera)
        if self.flash > 0:
            self.draw_sprite(self.anim, frame, self.x, self.y, self.facing, flash=True, camera=camera)
        elif self.state in self.TELEGRAPH_STATES:
            glow = GLOW_OPACITY * (0.5 + 0.5 * math.sin(self.time * config.BOSS_GLOW_SPEED))
            self.draw_sprite(self.anim, frame, self.x, self.y, self.facing, glow, flash=True, camera=camera)
        if self.shield_fx:
            self.shield_fx.draw(camera)

    def draw_front(self, camera):
        """HUD 위에 그리는 배너, 대사 띠, 암전."""
        if self.banner_timer > 0:
            mid = config.SCREEN_W / 2
            title, sub = self.banner
            draw_text(52, mid, BANNER_Y, title, BANNER_COLOR, align=0.5, bold=True, shadow=True)
            draw_text(24, mid, BANNER_Y - 48, sub, BANNER_SUB_COLOR, align=0.5, shadow=True)
        if self.line:
            draw_rectangle(0, 0, config.SCREEN_W, DIALOGUE_BAR_H, 0, 0, 0, 255, True)
            self.line.draw()
        if self.black > 0:
            draw_overlay('assets/ui/black.png', self.black)

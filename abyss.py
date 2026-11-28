"""스테이지 3 · 폭주하는 심연의 기믹.

심연 폭주(Rampage): 달리는 동안 적을 처치하면 폭주 게이지가 차고, 다 차면 잠깐 빨라지며 장애물과 적, 탄을 부수고 지나간다.
심연의 눈 추격전(AbyssChase): 달리기 절반 지점에서 화면 왼쪽의 어둠이 깨어나 쫓아온다. 촉수 물결과 바닥 촉수를 피하다가,
앞질러 와 다가오는 거대한 눈을 물리기 전에 베거나 일섬으로 꿰뚫는다. 세 번 맞히면 어둠이 물러난다.
"""
import math
import random

from pico2d import draw_rectangle

import config
import game_world
from memories import ShadowHands, draw_sheet
from monster import Monster
from sprite import Effect, Strip, get_image
from ui import draw_overlay, draw_text

# 폭주 중에 부딪히면 부수는 것들. 공격 판정(player:strike)은 무적이라 그냥 지나간다.
SMASH_GROUPS = ('player:obstacle', 'player:monster', 'player:bullet')
RAMPAGE_FLAME_SCALE = 3
GAUGE_X = 20
GAUGE_Y = 62
GAUGE_W = 180
GAUGE_H = 10
GAUGE_TEXT_SIZE = 18
GAUGE_BG = (40, 28, 36)
GAUGE_FILL = (255, 140, 40)
GAUGE_ACTIVE = (255, 214, 90)
GAUGE_BORDER = (150, 110, 90)
BANNER_SIZE = 44
BANNER_Y = 470
BANNER_COLOR = (255, 196, 90)

WALL_FRAME_W = 360
WALL_FPS = 6
# 어둠 그림의 오른쪽 가장자리가 프레임 왼쪽에서 이만큼(px) 들어와 있다.
WALL_EDGE_IN_IMAGE = 281
WAVE_FRAME_W = 160
WAVE_FPS = 14
WAVE_SCALE = 1.5
EYE_FX = 'abyss-eye'
# abyss-eye 시트에서 눈동자 가운데가 기준점보다 이만큼(그림 px) 위에 있다.
EYE_CENTER = 62
EYE_WALL_SCALE = 2.6
CHASE_NAME_SIZE = 22
CHASE_BAR_W = 300
CHASE_BAR_H = 10
CHASE_BAR_Y = config.SCREEN_H - 112
CHASE_HINT_SIZE = 20
CHASE_TEXT_COLOR = (230, 210, 255)
CHASE_BAR_FILL = (150, 80, 230)
CHASE_BAR_BG = (30, 20, 40)
CHASE_WARN_COLOR = (255, 120, 140)


class Rampage:
    """스테이지 3 달리기 구간의 심연 폭주. 처치할 때마다 게이지가 차고(일섬이나 게이지 처치는 두 칸), 다 차면 RAMPAGE_TIME 동안
    빨라지며 부딪힌 장애물과 적, 탄을 부수고 지나간다. 그동안 다치지 않지만 낭떠러지에 떨어지면 그대로 죽는다."""

    def __init__(self, player):
        self.player = player
        self.gauge = 0
        self.timer = 0
        self.time = 0
        self.flames = None

    def available(self):
        return self.player.stage == config.RAMPAGE_STAGE and self.player.boss is None

    def active(self):
        return self.timer > 0

    def on_kill(self, strong):
        if self.active() or not self.available():
            return
        self.gauge = min(config.RAMPAGE_GOAL, self.gauge + (2 if strong else 1))
        if self.gauge >= config.RAMPAGE_GOAL:
            self.start()

    def start(self):
        player = self.player
        self.gauge = 0
        self.timer = config.RAMPAGE_TIME
        self.time = 0
        player.camera.shake(*config.RAMPAGE_START_SHAKE)
        game_world.add_object(Effect('charge-up', 0, 0, player), game_world.LAYER_EFFECT)
        self.flames = Effect('burning', 0, 0, player, scale=RAMPAGE_FLAME_SCALE, loop=True)
        game_world.add_object(self.flames, game_world.LAYER_EFFECT)

    def end(self):
        self.timer = 0
        game_world.remove_object(self.flames)
        self.flames = None
        # 부수던 장애물 속에서 끝나도 바로 맞지 않게 잠깐 무적을 남긴다.
        self.player.invincible_timer = max(self.player.invincible_timer, config.RAMPAGE_END_INVINCIBLE)

    def update(self, dt):
        self.time += dt
        if self.active():
            self.timer -= dt
            if self.timer <= 0 or not self.available():
                self.end()

    def smash(self, group, other):
        """폭주 중에 부딪힌 것을 부순다. 적은 일섬에 베인 것처럼 처치하고, 장애물과 탄은 터뜨려 없앤다. 공격 판정은 그냥 지나간다."""
        if group == 'player:monster':
            other.on_dash_hit()
        elif group in ('player:obstacle', 'player:bullet'):
            left, bottom, right, top = other.get_bb()
            game_world.remove_object(other)
            game_world.add_object(Effect('dirt-explosion', (left + right) / 2, bottom), game_world.LAYER_EFFECT)
            self.player.camera.shake(*config.RAMPAGE_SMASH_SHAKE)

    def draw(self, camera):
        if not self.available():
            return
        if self.active():
            pulse = 0.5 + 0.5 * math.sin(self.time * config.RAMPAGE_PULSE_SPEED)
            draw_overlay('assets/ui/rampage_vignette.png', config.RAMPAGE_VIGNETTE * (0.6 + 0.4 * pulse))
            if self.time < config.RAMPAGE_BANNER_TIME:
                draw_text(BANNER_SIZE, config.SCREEN_W / 2, BANNER_Y, '심연 폭주!', BANNER_COLOR, align=0.5)
            ratio = self.timer / config.RAMPAGE_TIME
            fill = GAUGE_ACTIVE
        else:
            ratio = self.gauge / config.RAMPAGE_GOAL
            fill = GAUGE_FILL
        draw_text(GAUGE_TEXT_SIZE, GAUGE_X, GAUGE_Y + GAUGE_H + 12, '폭주', fill)
        left = GAUGE_X + 48
        draw_rectangle(left, GAUGE_Y + 6, left + GAUGE_W, GAUGE_Y + 6 + GAUGE_H, *GAUGE_BG, 255, True)
        draw_rectangle(left, GAUGE_Y + 6, left + GAUGE_W * ratio, GAUGE_Y + 6 + GAUGE_H, *fill, 255, True)
        draw_rectangle(left, GAUGE_Y + 6, left + GAUGE_W, GAUGE_Y + 6 + GAUGE_H, *GAUGE_BORDER, 255, False)


class AbyssWave:
    """심연의 어둠이 뒤에서 날리는 촉수 물결. 'low'는 바닥을 스쳐 점프로, 'high'는 머리 높이로 와 슬라이딩으로 피한다."""

    def __init__(self, x, kind, player):
        self.x = x
        self.player = player
        self.time = 0
        self.w, self.bottom, self.top = config.LORD_WAVE_LOW if kind == 'low' else config.LORD_WAVE_HIGH
        self.strip = Strip('assets/monster/abyss_wave.png', WAVE_FRAME_W, WAVE_SCALE)

    def update(self, dt):
        self.time += dt
        self.x += (self.player.run_speed() + config.ABYSS_WAVE_SPEED) * dt
        if self.x - self.w > self.player.camera.x + config.SCREEN_W:
            game_world.remove_object(self)

    def draw(self, camera):
        y = config.GROUND_TOP + (self.bottom + self.top) / 2
        self.strip.draw(int(self.time * WAVE_FPS) % self.strip.count, self.x - camera.x, y - camera.y)

    def get_bb(self):
        return self.x - self.w / 2, config.GROUND_TOP + self.bottom, self.x + self.w / 2, config.GROUND_TOP + self.top

    def handle_collision(self, group, other):
        pass


class AbyssTendrils(ShadowHands):
    """어둠이 플레이어 앞 바닥에서 솟게 하는 촉수. 다가가는 동안 솟아 있으므로 점프로 넘는다."""
    FX = 'abyss-tendrils'
    WARNING = config.ABYSS_TENDRIL_WARNING
    HIT = config.ABYSS_TENDRIL_HIT
    W = config.ABYSS_TENDRIL_W
    H = config.ABYSS_TENDRIL_H


class AbyssEye(Monster):
    """앞질러 와 다가오는 심연의 눈. 베기, 일섬, 각인 효과에 맞으면 처치되는 대신 추격전에 알린다."""
    GOLD = 0
    DASH_BONUS = 0
    AIRBORNE = True
    CONTACT_DAMAGE = False

    def __init__(self, chase, screen_x):
        player = chase.player
        super().__init__(player.camera.base_x + screen_x, config.GROUND_TOP + config.ABYSS_EYE_Y, player)
        self.chase = chase
        self.screen_x = screen_x
        self.time = 0

    def update(self, dt):
        self.time += dt
        self.x = self.player.camera.base_x + self.screen_x
        self.y = config.GROUND_TOP + config.ABYSS_EYE_Y + config.ABYSS_EYE_BOB * math.sin(self.time * config.ABYSS_EYE_BOB_SPEED)

    def kill(self, by_dash=False, bonus=0, perfect=False):
        if self.dead:
            return
        self.dead = True
        game_world.remove_object(self)
        self.chase.eye_hit(self, by_dash, perfect)

    def draw(self, camera):
        draw_sheet(EYE_FX, self.time, self.x - camera.x, self.y - EYE_CENTER * config.ABYSS_EYE_SCALE - camera.y, config.ABYSS_EYE_SCALE)

    def get_bb(self):
        r = config.ABYSS_EYE_R
        return self.x - r, self.y - r, self.x + r, self.y + r

    def dash_y(self):
        return self.y - config.PLAYER_H / 2


class AbyssChase:
    """스테이지 3 중반의 추격전. 카메라가 start_x에 닿으면 화면 왼쪽에서 어둠이 깨어나 쫓아온다.
    촉수 물결(낮게, 높게)과 바닥 촉수를 몇 번 날린 뒤, 눈이 앞질러 나타나 다가온다. 물리기 전에 맞히면 한 번 맞은 것이고,
    ABYSS_HITS번 맞으면 어둠이 물러난다. 쫓기는 동안은 평지만 이어지고 달린 시간을 세지 않는다."""
    NAME = '심연의 눈'

    def __init__(self, start_x, player):
        self.player = player
        self.start_x = start_x
        self.state = 'wait'
        self.time = 0
        self.clock = 0
        self.hits = 0
        self.advance = 0
        self.attacks_left = 0
        self.attack = 'low'
        self.eye = None
        self.wall = Strip('assets/monster/abyss_wall.png', WALL_FRAME_W, 1)
        player.abyss = self

    def enter(self, state):
        self.state = state
        self.time = 0

    def edge_x(self):
        """화면에서 어둠의 오른쪽 가장자리. 공격을 준비하는 동안 조금 더 밀고 들어온다."""
        lunge = config.ABYSS_WALL_LUNGE if self.state in ('wave', 'tendrils') else 0
        return config.ABYSS_WALL_EDGE * self.advance + lunge * min(1, self.time / config.ABYSS_WAVE_WINDUP)

    def update(self, dt):
        self.time += dt
        self.clock += dt
        player = self.player
        camera = player.camera
        if self.state == 'wait':
            if camera.base_x >= self.start_x:
                camera.shake(*config.ABYSS_RISE_SHAKE)
                self.enter('rise')
        elif self.state == 'rise':
            self.advance = min(1, self.time / config.ABYSS_RISE_TIME)
            if self.time >= config.ABYSS_INTRO_TIME:
                self.start_attacks()
        elif self.state == 'ready':
            if self.time >= config.ABYSS_GAP:
                if self.attacks_left > 0:
                    self.attacks_left -= 1
                    self.attack = random.choice(('low', 'high', 'tendrils'))
                    self.enter('tendrils' if self.attack == 'tendrils' else 'wave')
                    if self.attack == 'tendrils':
                        self.raise_tendrils()
                else:
                    self.show_eye()
        elif self.state == 'wave':
            if self.time >= config.ABYSS_WAVE_WINDUP:
                wave = AbyssWave(camera.x + config.ABYSS_WAVE_START_X, self.attack, player)
                game_world.add_object(wave, game_world.LAYER_EFFECT)
                game_world.add_collision_pair('player:strike', None, wave)
                self.enter('ready')
        elif self.state == 'tendrils':
            if self.time >= config.ABYSS_TENDRIL_STATE_TIME:
                self.enter('ready')
        elif self.state == 'eye':
            self.eye.screen_x -= config.ABYSS_EYE_APPROACH * dt
            if self.eye.screen_x <= config.ABYSS_EYE_BITE_X:
                self.bite()
        elif self.state == 'retreat':
            self.advance = max(0, 1 - self.time / config.ABYSS_RETREAT_TIME)
            if self.time >= config.ABYSS_RETREAT_TIME + config.ABYSS_CLEAR_TEXT_TIME:
                player.abyss = None
                game_world.remove_object(self)

    def start_attacks(self):
        self.attacks_left = random.randint(*config.ABYSS_ATTACKS)
        self.enter('ready')

    def raise_tendrils(self):
        player = self.player
        x = player.x + player.run_speed() * config.ABYSS_TENDRIL_LEAD
        for i in range(config.ABYSS_TENDRIL_COUNT):
            game_world.add_object(AbyssTendrils(x + i * config.ABYSS_TENDRIL_GAP), game_world.LAYER_EFFECT)

    def eye_wall_pos(self):
        return self.edge_x() - config.ABYSS_EYE_WALL_IN, config.GROUND_TOP + config.ABYSS_EYE_WALL_Y

    def show_eye(self):
        # 어둠 속의 눈이 감기고 플레이어 앞에 나타난다.
        x, y = self.eye_wall_pos()
        camera = self.player.camera
        game_world.add_object(Effect('blink-out', camera.base_x + x, y, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)
        self.eye = AbyssEye(self, config.ABYSS_EYE_SPAWN_X)
        game_world.add_object(self.eye, game_world.LAYER_MONSTER)
        for group in ('player:monster', 'sword:monster', 'shard:monster'):
            game_world.add_collision_pair(group, None, self.eye)
        game_world.add_object(Effect('blink-in', self.eye.x, self.eye.y - config.PLAYER_H / 2, speed=config.BLINK_FX_SPEED),
                              game_world.LAYER_EFFECT)
        self.enter('eye')

    def eye_hit(self, eye, by_dash, perfect):
        self.player.play_hit_feedback(eye, by_dash, perfect)
        self.hits += 1
        self.eye = None
        if self.hits >= config.ABYSS_HITS:
            self.defeat(eye)
        else:
            self.start_attacks()

    def bite(self):
        """맞히지 못한 눈이 플레이어를 물고 어둠으로 돌아간다."""
        eye = self.eye
        self.eye = None
        game_world.remove_object(eye)
        game_world.add_object(Effect('blink-out', eye.x, eye.y - config.PLAYER_H / 2, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)
        self.player.take_damage()
        self.start_attacks()

    def defeat(self, eye):
        player = self.player
        player.camera.shake(*config.ABYSS_DEFEAT_SHAKE)
        game_world.add_object(Effect('plasma-explosion', eye.x, eye.y), game_world.LAYER_EFFECT)
        player.gain_gold(config.ABYSS_GOLD, eye.x, eye.y)
        self.enter('retreat')

    def draw(self, camera):
        if self.state == 'wait':
            return
        edge = self.edge_x()
        frame = int(self.clock * WALL_FPS) % self.wall.count
        self.wall.draw(frame, edge - WALL_EDGE_IN_IMAGE + WALL_FRAME_W / 2, config.SCREEN_H / 2)
        if self.state not in ('eye', 'retreat'):
            x, y = self.eye_wall_pos()
            draw_sheet(EYE_FX, self.clock, x, y - EYE_CENTER * EYE_WALL_SCALE - camera.y, EYE_WALL_SCALE)
        if self.state == 'wave':
            # 물결이 지나갈 높이를 먼저 붉게 깔아 점프할지 슬라이딩할지 알린다.
            _, bottom, top = config.LORD_WAVE_LOW if self.attack == 'low' else config.LORD_WAVE_HIGH
            get_image('assets/ui/warning.png').draw_to_origin(edge, config.GROUND_TOP + bottom - camera.y, config.ABYSS_WARN_W, top - bottom)
        self.draw_ui()

    def draw_ui(self):
        center = config.SCREEN_W / 2
        draw_text(CHASE_NAME_SIZE, center, CHASE_BAR_Y + 24, self.NAME, CHASE_TEXT_COLOR, align=0.5)
        left = center - CHASE_BAR_W / 2
        ratio = 1 - self.hits / config.ABYSS_HITS
        draw_rectangle(left, CHASE_BAR_Y, left + CHASE_BAR_W, CHASE_BAR_Y + CHASE_BAR_H, *CHASE_BAR_BG, 255, True)
        draw_rectangle(left, CHASE_BAR_Y, left + CHASE_BAR_W * ratio, CHASE_BAR_Y + CHASE_BAR_H, *CHASE_BAR_FILL, 255, True)
        if self.state == 'rise':
            draw_text(BANNER_SIZE, center, BANNER_Y, '심연이 깨어났다!', CHASE_TEXT_COLOR, align=0.5)
            draw_text(CHASE_HINT_SIZE, center, BANNER_Y - 44, '물결은 점프·슬라이딩, 바닥 촉수는 점프로 피하고 다가오는 눈을 베어라',
                      CHASE_TEXT_COLOR, align=0.5)
        elif self.state == 'eye':
            draw_text(CHASE_HINT_SIZE, center, CHASE_BAR_Y - 30, '눈이 다가온다! 물리기 전에 베거나 일섬으로 꿰뚫어라', CHASE_WARN_COLOR, align=0.5)
        elif self.state == 'retreat':
            draw_text(BANNER_SIZE, center, BANNER_Y, '심연이 물러났다', CHASE_TEXT_COLOR, align=0.5)
